# Landminecar

25.12 光电赛“地雷占点”整机工程，包含 STM32F103C8T6 主控端与 K230 视觉端。STM32 负责双编码电机定距/定角度行驶、姿态采集和底盘控制；K230 负责目标检测与位置判断，并通过 UART 与 STM32 协同完成比赛任务。

## 仓库结构

```text
.
├── Core/                  # STM32CubeMX 生成代码、主循环、中断和业务控制
├── Drivers/               # STM32 HAL/CMSIS 驱动
├── BSP/                   # 电机、编码器、OLED、JY62 等板级功能
├── cmake/                 # STM32 CMake 构建脚本
├── Smartcar1.0.ioc        # STM32CubeMX 工程配置
├── vision-k230/           # K230 检测脚本、UART 模块和 Kmodel
├── docs/
│   └── communication_protocol.md
├── README.md
└── .gitignore
```

## 系统分工

| 子系统 | 平台 | 主要职责 |
| --- | --- | --- |
| 主控电控 | STM32F103C8T6 | 双编码电机控制、定距行驶、JY62 姿态、角度控制、OLED 状态显示 |
| 视觉检测 | K230 | PipeLine/AnchorBaseDet 模型推理、地雷灯目标检测、位置结果输出 |
| 通信链路 | UART2 / UART3 | K230 向 STM32 下发检测数据，STM32 回传电机和姿态数据 |

## STM32 电控端

### 开发环境

- STM32CubeMX / STM32 HAL
- CMake + Ninja 或 VS Code CMake 工具
- ARM GNU Embedded Toolchain（`arm-none-eabi-gcc`）

### 构建

```powershell
cmake --preset Debug
cmake --build --preset Debug
```

也可以用 STM32CubeMX/e² studio 打开 `Smartcar1.0.ioc`。修改 CubeMX 配置后，应重新生成代码，并检查 `USER CODE` 区域和 `BSP/` 中的业务逻辑是否仍然存在。

### 主要入口

- `Core/Src/main.c`：系统初始化、主循环、比赛状态机和任务调度
- `Core/Src/motor.c`：编码器、电机 PWM、位置/角度控制
- `Core/Src/jy62.c`：JY62 姿态数据接收和偏航角解析
- `Core/Src/upper.c`：STM32 → K230 状态回传帧
- `BSP/Src/`：电机、OLED 和其他板级驱动

## K230 视觉端

K230 文件位于 [`vision-k230/`](vision-k230/)，当前包含目标检测脚本、UART 协议实现、PipeLine 任务代码和 `AnchorBaseDet` 模型。

当前主检测脚本为 `det_video_3.0.py`，依赖 K230/Maix 固件提供的 `libs.PipeLine`、`libs.PlatTasks`、`libs.Utils` 以及 `media.*` 模块。仓库中的 Kmodel 文件需要部署到设备存储卡，并按脚本中的路径准备 `deploy_config.json` 和相关运行库后才能运行。

## 通信协议

双向 UART 帧格式、字段顺序和校验方式见 [`docs/communication_protocol.md`](docs/communication_protocol.md)。修改视觉输出字段时，必须同步修改 STM32 接收解析、K230 发送代码和协议文档。

## 开发与测试约定

- STM32 和 K230 分别构建、烧录和调试，K230 Python 文件不参与 STM32 CMake 编译。
- 修改电机 PWM、编码器换算、目标角度或视觉方向映射后，先抬轮低速测试，再进行实车测试。
- 通信测试应覆盖启动、正常检测、目标丢失、急停和比赛完成五种情况。
- K230 模型、阈值和部署配置应记录版本；不要把运行时生成的视频、日志和临时数据提交到仓库。
- CubeMX 生成文件不要随意手改，用户代码优先放在 `USER CODE` 区域、`BSP/` 或明确的业务源文件中。

## 当前限制

- K230 端依赖的部分 `libs/` 运行库和 `deploy_config.json` 不在本仓库快照中，需要从对应 K230 固件/部署包准备。
- 当前协议虽然已从代码整理出来，但仍建议通过逻辑分析仪或串口抓包确认接线、端口和现场数据。
- 本仓库暂未提供统一硬件接线图和完整赛事流程说明。

## 许可证

仓库当前未提供统一许可证文件。对外发布前，请确认 STM32 HAL、CMSIS、K230/Maix 组件、模型文件和项目自有代码的许可边界。
