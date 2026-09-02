# K230 视觉子项目

本目录包含地雷占点比赛的 K230 视觉检测程序。当前实现使用 K230/Maix 的 PipeLine 运行框架加载 `AnchorBaseDet` 模型，对摄像头画面进行目标检测，并通过 UART 输出检测结果。

## 文件说明

- `det_video_3.0.py`：当前主要目标检测入口。
- `K230uart.py`：UART 帧编码/解码工具，负责 0xFF 帧头、长度、16 位小端数据和 0D 0A 帧尾。
- `PlatTasks.py`：目标检测任务封装。
- `best_AnchorBaseDet_can2_5_s_20251205163340.kmodel`：当前仓库提供的 AnchorBaseDet 模型文件。

## 运行依赖

脚本依赖 K230 固件提供的 `libs.PipeLine`、`libs.PlatTasks`、`libs.Utils`、`media.sensor`、`media.display` 和 `media.media`。此外，`det_video_3.0.py` 会从 `/sdcard/mp_deployment_source/` 读取 `deploy_config.json` 和模型路径配置；这些部署文件不在当前仓库中，需要在设备端准备。

## UART

默认使用 UART2，TX GPIO11、RX GPIO12，115200、8N1。发送帧的详细格式见 [`../docs/communication_protocol.md`](../docs/communication_protocol.md)。修改发送参数顺序时，必须同步修改 STM32 接收端。

## 部署建议

1. 将本目录脚本、`K230uart.py`、`PlatTasks.py` 和模型文件复制到 K230 的部署目录。
2. 准备与模型匹配的 `deploy_config.json`、标签和运行库。
3. 确认摄像头、显示模式、UART 引脚与实际硬件一致。
4. 先单独验证模型输出，再连接 STM32 做通信联调。
5. 比赛使用前固定入口脚本和模型版本，避免误运行旧脚本。
