---
name: eval-model
description: 仅在用户显式调用 eval_model 或 $eval-model 时使用。评估目标检测模型在 Val 和 Test 上的 COCO bbox mAP、AP50 至 AP95 各阈值、FPS 和单图 Latency，适用于 RT-DETR、SFDNet、MMDetection 及其他可导出检测结果的框架。
---

# eval_model

仅手动调用。默认完成两套数据的精度和速度评估。用户指定子集、设备、输出位置或只要脚本时按其要求执行。

## 运行前先确认 GPU

每次独立启动 GPU 评估时，必须先向用户提问并等待明确回复。即使本次请求中已给出卡号，也要在启动前确认一次。仅分析已有预测文件、明确要求纯 CPU 运行时跳过此步骤。

1. 在目标机器上用 `nvidia-smi --query-gpu=index,uuid,name,memory.free,memory.total,utilization.gpu --format=csv` 只读查询，列出调度允许使用的物理卡号、型号、空闲显存和利用率。无法查询时说明情况，请用户按目标机器实际编号选择，不猜测设备。
2. 未指定时问“本次 Val、Test 精度评估和 FPS、Latency 测速使用哪张物理 GPU？请回复卡号或 UUID。”已指定时问“本次全部评估和测速确认使用 GPU N 吗？也可以指定其他卡号。”用实际卡号替换 N。确认前不得初始化 CUDA、加载模型或启动推理。不得默认选 GPU 0、历史卡号或最空闲的卡。
3. 确认一次覆盖本次全部划分和测速。核对物理编号与 UUID，遵守调度和容器可见范围。在导入框架前仅为评估子进程设置 `CUDA_VISIBLE_DEVICES`，单卡进程内使用 `cuda:0`。记录实际设备与负载。卡号无效、映射不明或需要换卡时暂停并重新询问，禁止自动换卡、切换 CPU 或关闭其他进程。
4. 若只交付可运行脚本，将同样的选择和确认放在脚本入口。空输入或非交互环境无明确确认时退出并提示用法，禁止静默启动。

## 确认实验

1. 阅读当前项目的测试入口、配置、类别映射、数据路径、后处理及权重保存逻辑。复用项目环境和注册流程。优先使用用户指定权重，否则按本次训练的 Val bbox mAP 选最佳权重。多个候选时核对训练日志和实验标识，不能按文件名中的最大轮次选择。Val 与 Test 固定同一份权重、EMA 选择、输入尺寸、精度和后处理。禁止根据 Test 调参或选权重。
2. 从配置读取两套独立标注、图像目录和样本数。检查类别、划分重叠和实际载入的图像 ID，保留空背景图。若缺 Test、无标签或仅有预测文件，明确可做的部分。不可用 Val 代替 Test。优先用现有上下文，仅追问会改变结果的缺失项。
3. 默认只读模型及原始数据，在实验目录 eval_model/<运行标识>/ 下按 val、test 分目录保存，不覆盖旧结果。

## 检测精度

- 使用原生测试变换及推理后处理，关闭随机增强。记录 score 阈值、NMS、top-k 和 maxDets，不擅自加入可视化置信度过滤。验证每张图只评估一次，包括没有预测的图。
- 对每个 split 分别取得 COCOeval 的 bbox 对象，在 evaluate 和 accumulate 后调用 [eval_metrics.py](scripts/eval_metrics.py) 的 ap_metrics。也可以导出 COCO 预测列表后逐套运行下方命令。使用原图像素 xywh、原始 image_id、category_id、score。annotation id 从正整数开始，必要时只重编号副本的 annotation id。不得改动类别或图像 ID 来凑数。
- 标准口径为 area=all，useCats=1，每图每类 maxDets=100，101 个召回点。mAP 即 AP@[.50:.05:.95]。按 IoU 在 precision[T,R,K,A,M] 中取对应切片，对有效项求均值，忽略 -1，保留 0。无有效项记为 N/A。每项先用原始精度计算，再统一显示 0–1 四位小数。AP50、AP75 与原始摘要交叉验证。禁止从 mAP 插值推算其余 AP。

```bash
python <技能目录>/scripts/eval_metrics.py <该划分GT.json> <该划分预测.json> <新输出路径.json>
```

## 实测速度

- 使用同一套模型和各自独立的完整 loader。默认单卡、batch=1、FP32、eval、无梯度，每个划分单独预热 16 次后从头完整计时 5 遍。样本数从数据加载器核实。记录软件版本、输入尺寸和实际精度。禁止用训练 time、ETA 或模拟数据填正式结果。
- 从脚本导入 benchmark(step, loader, device)。step 接收已加载的单张 CPU batch，包含传至 GPU、模型内预处理、前向与最终框后处理。排除读盘、外部数据管线、指标计算、绘图和写盘。GPU 每次计时前后同步。FPS = 总计时图数 / 总秒数，Latency = 1000 × 总秒数 / 总计时图数，单位 ms/img。检查单张串行模式下两者乘积约 1000。标明此为模型推理链路耗时。其他口径分列。
- SFDNet 先加载项目修改版 MMEngine、MMDetection 和自定义注册模块，检查 epoch 接口。使用 runner.model.test_step 和当前划分的 loader。若采用原生 benchmark，核实它实际读取的 test_dataloader，Val 要指向验证集，检查 psutil 和预热剔除方式。RT-DETR 包含项目 PostProcessor，传入正确的原图尺寸，避免重复后处理。跨模型比较前对齐计时边界。

## 交付

保存权重路径、运行命令、环境、配置、原始日志、各划分指标与汇总 JSON/CSV。精度和速度分开运行，失败时保留已完成结果，按同一权重和配置补跑缺项。无法访问目标服务器时交付可直接执行的脚本和结果读取命令，标明未实测。仅有预测文件时可算 AP，速度需真实推理。

在回复中先列摘要，再列逐阈值表，最后说明选权重依据、测速范围及异常。缺失项说明原因。

| 划分 | 图片数 | mAP@50:95 | AP50 | AP75 | FPS ↑ | Latency (ms/img) ↓ |
|---|---:|---:|---:|---:|---:|---:|
| Val | | | | | | |
| Test | | | | | | |

| IoU 指标 | Val | Test |
|---|---:|---:|
| AP50 | | |
| AP55 | | |
| AP60 | | |
| AP65 | | |
| AP70 | | |
| AP75 | | |
| AP80 | | |
| AP85 | | |
| AP90 | | |
| AP95 | | |
