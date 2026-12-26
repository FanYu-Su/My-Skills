---
name: yaml_style
description: 仅在用户显式调用 $yaml_style 或点选 yaml_style 时使用。按个人习惯生成、修改或重排 RT-DETR 的 YAML 配置，统一分区、字段顺序、缩进和行内写法。
---

# yaml_style

读取[完整排版样例](references/ssdd.yaml)，按本次请求和目标项目确定配置内容。样例中的数据集、路径、模型、增强和超参数只用于展示写法。

## 先确定输出范围

- 新建完整 RT-DETR 配置时，默认写成一个文件。修改已有配置时保留原有继承关系、`__include__` 顺序、自定义字段和注释。只改用户指定的值。
- 只要片段就只给对应片段。缺少的分区和字段不从样例补齐。其他类型的 YAML 沿用原有结构，只套用适用的排版规则。

## 完整配置的顺序

按下面的顺序排列已有字段。各大段之间留一个空行，段内连续书写。未列出的字段保留在所属模块内，维持它们的相对顺序。分区标题照写，保留大小写和空格。

1. 首行写 `task: detection`（检测任务）。有前置引用时保留在原位。
2. `#Dataset&Dataloader` 下依次写 `num_classes`、`remap_mscoco_category`、`train_dataloader`、`val_dataloader`、`test_dataloader`。
   - 每个加载器依次写 `type`、`dataset`、`shuffle`、`batch_size`、`num_workers`、`drop_last`、`collate_fn`。
   - 数据集内依次写 `type`、`img_folder`、`ann_file`、`transforms`、`return_masks`。各划分的路径和增强独立保留。
3. `# optimizer` 下依次写 `sync_bn`、`find_unused_parameters`、`use_amp`、`scaler`、`use_ema`、`ema`、`epoches`、`clip_max_norm`、`optimizer`、`lr_scheduler`。优化器内先写 `type` 和参数组，再写全局超参数。
4. `# Model` 下先写 `model`、`criterion`、`postprocessor`，再写模型主块及其 backbone、encoder、decoder 配置块，然后写 `use_focal_loss`、`debug_grad`、后处理器和损失函数配置块。块名跟随实际引用的类名，`matcher` 留在损失函数内部。
5. 最后一段单独写 `output_dir`。

## 排版要点

- 每层缩进两个空格，键和值之间用冒号加一个空格，逗号后留一个空格。列表的 `-` 与所属键对齐，列表项的后续字段再缩进两个空格。
- `ops` 每行一个行内映射，`type` 放在首位。优化器的 `params` 每组用块映射。两种写法如下。

```yaml
transforms:
  type: Compose
  ops:
  - {type: Resize, size: [640, 640]}
  - {type: ToImageTensor}
```

```yaml
optimizer:
  type: AdamW
  params:
  - params: backbone
    lr: 1.0e-05
  - params: ^(?=.*encoder(?=.*bias|.*norm.*weight)).*$
    weight_decay: 0.0
```

- 尺寸、通道、步长、`multi_scale`、`betas`、`milestones` 等标量列表用单行 `[...]`。损失项沿用 `losses: ['vfl', 'boxes', ]` 的写法。损失和匹配器的 `weight_dict` 各用一行 `{...}`。
- 新写布尔值通常用 `true`、`false`，`remap_mscoco_category` 和 `find_unused_parameters` 沿用大写首字母。空字符串写 `''`。路径和类名能安全解析为字符串时直接写。保留必要引号、科学计数法和正则表达式。
- 原有注释跟随对应字段。聊天中直接给配置时用一个 `yaml` 代码块，写入文件时只写 YAML 正文。

## 交付前核对

用项目可用的 YAML 解析器检查语法和重复键。仅排版时，核对前后的键、值、类型、列表顺序和重复项一致。特别保留 `epoches` 的拼写、`multi_scale` 中重复的尺寸、增强顺序及优化器分组。不要把聊天转义符或 HTML 空格实体写入配置。
