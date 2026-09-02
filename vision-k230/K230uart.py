import time
from machine import UART, FPIOA

# OpenMV 串口通信协议实现 - K230移植版
# 协议格式：帧头(0xFF) + 数据长度N(8位) + N个16位数据（小端模式，低8位在前） + 帧尾(0x0D, 0x0A)

class SerialProtocol():
    HEAD = 0xFF
    TAIL1 = 0x0D
    TAIL2 = 0x0A

    def __init__(self, uart_id=UART.UART2, baudrate=115200, tx_pin=None, rx_pin=None):
        '''
        初始化K230 UART
        参数说明：
        - uart_id: UART编号，可用值 UART.UART1, UART.UART2, UART.UART4 [citation:1]
        - baudrate: 波特率，默认115200
        - tx_pin: 发送引脚GPIO编号（可选，需配合FPIOA配置）
        - rx_pin: 接收引脚GPIO编号（可选，需配合FPIOA配置）
        '''
        # 配置引脚功能（如果指定了引脚）
        if tx_pin is not None and rx_pin is not None:
            fpioa = FPIOA()
            # 根据UART ID配置对应的引脚功能
            if uart_id == UART.UART1:
                fpioa.set_function(tx_pin, FPIOA.UART1_TXD)
                fpioa.set_function(rx_pin, FPIOA.UART1_RXD)
            elif uart_id == UART.UART2:
                fpioa.set_function(tx_pin, FPIOA.UART2_TXD)
                fpioa.set_function(rx_pin, FPIOA.UART2_RXD)
            elif uart_id == UART.UART4:
                fpioa.set_function(tx_pin, FPIOA.UART4_TXD)
                fpioa.set_function(rx_pin, FPIOA.UART4_RXD)

        # 初始化UART [citation:1][citation:3]
        self.uart = UART(uart_id, baudrate=baudrate, bits=UART.EIGHTBITS,
                        parity=UART.PARITY_NONE, stop=UART.STOPBITS_ONE)
        self.buffer = bytearray()  # 接收缓冲区

    def is_valid(self, raw_data: bytes) -> tuple:
        '''判断数据是否有效，返回(状态码, 冗余字节数)'''
        bytes_redundant = 0
        index = 0

        # 查找帧头
        for a in raw_data:
            if a != self.HEAD:
                index += 1
            else:
                break
        bytes_redundant = index

        # 检查数据长度是否足够（至少帧头+长度+帧尾）
        if len(raw_data[index:]) < 4:
            return (-1, bytes_redundant)

        # 解析数据长度（8位无符号整数）
        data_count = raw_data[index + 1]
        expected_length = 2 + data_count * 2 + 2  # 帧头(1) + 长度(1) + 数据(N*2) + 帧尾(2)

        # 检查整体长度
        if len(raw_data) - bytes_redundant < expected_length:
            return (-2, bytes_redundant)

        # 检查帧尾
        if (raw_data[index + expected_length - 2] != self.TAIL1 or
            raw_data[index + expected_length - 1] != self.TAIL2):
            return (-3, bytes_redundant)

        return (0, bytes_redundant)

    def length(self, raw_data: bytes) -> int:
        '''获取有效数据包的整体长度'''
        if len(raw_data) < 4 or raw_data[0] != self.HEAD:
            return -1
        data_count = raw_data[1]
        return 2 + data_count * 2 + 2

    def encode(self, *args) -> bytes:
        '''编码16位数据（支持整数列表或bytes）'''
        frame = bytearray()
        frame.append(self.HEAD)

        if len(args) == 1 and isinstance(args[0], bytes):
            # 处理bytes类型输入
            payload = args[0]
            data_count = len(payload) // 2
            frame.append(data_count)

            for i in range(0, len(payload), 2):
                if i + 1 < len(payload):
                    low_byte = payload[i]
                    high_byte = payload[i + 1]
                    frame.append(low_byte)
                    frame.append(high_byte)
        else:
            # 处理整数列表（16位有符号整数）
            data_list = args
            frame.append(len(data_list))

            for data in data_list:
                # 小端模式：低8位在前，高8位在后
                low_byte = data & 0xFF
                high_byte = (data >> 8) & 0xFF
                frame.append(low_byte)
                frame.append(high_byte)

        frame.append(self.TAIL1)
        frame.append(self.TAIL2)
        return bytes(frame)

    def decode(self, raw_data: bytes) -> list:
        '''解码为16位有符号整数列表'''
        if (len(raw_data) < 4 or raw_data[0] != self.HEAD or
            raw_data[-2] != self.TAIL1 or raw_data[-1] != self.TAIL2):
            return []

        data_count = raw_data[1]
        data_list = []

        for i in range(data_count):
            offset = 2 + i * 2
            low_byte = raw_data[offset]
            high_byte = raw_data[offset + 1]

            # 合并为16位有符号整数（处理负数补码）
            value = (high_byte << 8) | low_byte
            if value & 0x8000:  # 最高位为1表示负数
                value -= 0x10000
            data_list.append(value)

        return data_list

    def decode_as_list(self, raw_data: bytes) -> list:
        '''同decode，兼容原接口'''
        return self.decode(raw_data)

    def decode_as_bytes(self, raw_data: bytes) -> bytes:
        '''解码为原始字节流'''
        if (len(raw_data) < 4 or raw_data[0] != self.HEAD or
            raw_data[-2] != self.TAIL1 or raw_data[-1] != self.TAIL2):
            return b''
        data_count = raw_data[1]
        return raw_data[2:2 + data_count * 2]

    def send(self, *data):
        '''通过UART发送数据 [citation:1]'''
        encoded = self.encode(*data)
        self.uart.write(encoded)

    def receive(self) -> list:
        '''从UART接收并解析数据，返回整数列表 [citation:1]'''
        # 读取缓冲区数据
        if self.uart.any():  # 检查是否有数据可读
            data = self.uart.read(self.uart.any())  # 读取所有可用数据
            if data:
                self.buffer.extend(data)

        # 解析缓冲区
        if len(self.buffer) == 0:
            return []

        # 检查有效性
        valid, redundant = self.is_valid(self.buffer)
        if redundant > 0:
            self.buffer = self.buffer[redundant:]  # 移除冗余数据

        if valid == 0:
            # 解析有效数据
            packet_len = self.length(self.buffer)
            if packet_len > 0 and packet_len <= len(self.buffer):
                packet = bytes(self.buffer[:packet_len])
                self.buffer = self.buffer[packet_len:]  # 移除已解析数据
                return self.decode(packet)

        # 缓冲区过大时清理（防止溢出）
        if len(self.buffer) > 1024:
            self.buffer = bytearray()
        return []

    def deinit(self):
        '''释放UART资源 [citation:1]'''
        self.uart.deinit()

'''
# 使用示例
if __name__ == "__main__":
    # 示例1：使用UART2，默认引脚（GPIO11-TX, GPIO12-RX）[citation:4][citation:7]
    protocol = SerialProtocol(uart_id=UART.UART2, baudrate=115200, tx_pin=11, rx_pin=12)

    # 示例2：发送测试数据
    test_data = [1234, -5678, 9999]
    protocol.send(*test_data)
    print("发送数据:", test_data)

    # 示例3：接收数据（需要在另一设备发送符合协议的数据）
    time.sleep(0.1)
    received_data = protocol.receive()
    if received_data:
        print("接收数据:", received_data)

    # 使用完毕后释放资源
    protocol.deinit()
'''
