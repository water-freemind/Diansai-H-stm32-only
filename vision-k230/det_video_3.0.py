# -*- coding: utf-8 -*-
'''
Script: deploy_det_video.py
脚本名称：deploy_det_video.py

Description:
    This script runs a real-time object detection application on an embedded device.
    It uses a pipeline to capture video frames, performs inference using a pre-trained Kmodel,
    and displays the detection results (bounding boxes, class labels) on screen.

    The model configuration is loaded from the Canaan online training platform via a JSON config file.

脚本说明：
    本脚本在嵌入式设备上运行实时目标检测应用。它通过捕获视频帧，使用预训练的 Kmodel 进行推理，并在屏幕上显示检测结果（边界框、类别标签）。

    模型配置文件通过 Canaan 在线训练平台从 JSON 文件加载。

Author: Canaan Developer
作者：Canaan 开发者
'''


import os, gc
from libs.PlatTasks import DetectionApp
from libs.PipeLine import PipeLine
from libs.Utils import *

import time, sys, utime

from machine import UART

from machine import FPIOA

from media.sensor import *

from media.display import *

from media.media import *

from libs.K230uart import SerialProtocol


#串口通信初始化
fpioa = FPIOA()

fpioa.set_function(11, FPIOA.UART2_TXD)

fpioa.set_function(12, FPIOA.UART2_RXD)

uart = UART(UART.UART2, baudrate=9600, bits=UART.EIGHTBITS, parity=UART.PARITY_NONE, stop=UART.STOPBITS_ONE)


# 设置显示模式:选项包括“hdmi”、“lcd”、“lt9611”、“st7701”、“hx8399”
# “hdmi”默认设置为“lt9611”(分辨率为 1920x1080);“lcd”默认设置为“st7701”(分辨率为 800x480)
display_mode = "st7701"

# 确定用于RGB888P视频的输入尺寸
rgb888p_size = [800, 480]

# 为模型和配置设置根目录路径
root_path = "/sdcard/mp_deployment_source/"

# 加载部署配置
deploy_conf = read_json(root_path + "/deploy_config.json")
kmodel_path = root_path + deploy_conf["kmodel_path"]              # KModel路径
labels = deploy_conf["categories"]                                # 标签列表
confidence_threshold = deploy_conf["confidence_threshold"]        # 置信度阈值
nms_threshold = deploy_conf["nms_threshold"]                      # NMS阈值
model_input_size = deploy_conf["img_size"]                        # 模型输入尺寸
nms_option = deploy_conf["nms_option"]                            # NMS策略
model_type = deploy_conf["model_type"]                            # 检测模型类型
anchors = []
if model_type == "AnchorBaseDet":
    anchors = deploy_conf["anchors"][0] + deploy_conf["anchors"][1] + deploy_conf["anchors"][2]

# 推理配置
inference_mode = "video"                                          # 推理模式 “视频”
debug_mode = 0                                                    # 调试模式标志

# 创建并初始化 视频/显示 通道
pl = PipeLine(rgb888p_size=rgb888p_size, display_mode=display_mode)
pl.create()
display_size = pl.get_display_size()

# 初始化对象检测引用程序
det_app = DetectionApp(inference_mode,kmodel_path,labels,model_input_size,anchors,model_type,confidence_threshold,nms_threshold,rgb888p_size,display_size,debug_mode=debug_mode)

# 为模型配置预处理步骤
det_app.config_preprocess()
protocol = SerialProtocol(uart_id=UART.UART2, baudrate=115200, tx_pin=11, rx_pin=12)
# 主循环:捕获数据、进行推理、显示结果

# 记录开始时间
start_time = time.time()

# 初始化m值频次统计字典（key: m值，value: 出现次数）
m_counts = {}

while True:
    # 达到8秒则停止并传输最频繁的m值
    elapsed_time = time.time() - start_time
    if elapsed_time >= 7:
        print(f"已运行{elapsed_time:.1f}秒，即将停止程序")

        if m_counts:
            max_count = 0
            for count in m_counts.values():
                if count > max_count:
                    max_count = count

            most_frequent_m = None
            for m_val, count in m_counts.items():
                if count == max_count:
                    most_frequent_m = m_val
                    break

            User_Data = [most_frequent_m, 0, 0, 0, 0, 0, 0]
            protocol.send(*User_Data)
        else:
            User_Data = [2, 0, 0, 0, 0, 0, 0]
            protocol.send(*User_Data)
        break


    with ScopedTiming("total", 1):
        img = pl.get_frame()                          # 捕获当前帧
        res = det_app.run(img)                        # 推理检测
        det_app.draw_result(pl.osd_img, res)          # 绘制检测结果
        m = det_app.x(res)

        if m is not None:
            if m in m_counts:
                m_counts[m] += 1  # 已有该m值，频次+1
            else:
                m_counts[m] = 1   # 首次出现该m值，初始化频次为1
        pl.show_image()                               # 在显示屏上显示结果
        gc.collect()                                  # 执行垃圾回收操作


# 清理操作:只有在循环被中断(例如因集成开发环境的中断或外部干扰而中断)的情况下，这些代码才会执行
det_app.deinit()                                      # 解除检测应用程序的初始化状态
pl.destroy()                                          # 销毁通道实例



