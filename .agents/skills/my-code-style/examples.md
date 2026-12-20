# 用户确认的三种写法

## 固定分支逐个展开

```python
import torch
import torch.nn as nn


class Multi_Scale_Feature_Extraction(nn.Module):
    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.DWConv3 = nn.Conv2d(in_channels, in_channels, kernel_size=3, stride=1, padding=1, groups=in_channels)
        self.DWConv5 = nn.Conv2d(in_channels, in_channels, kernel_size=5, stride=1, padding=2, groups=in_channels)
        self.DWConv7 = nn.Conv2d(in_channels, in_channels, kernel_size=7, stride=1, padding=3, groups=in_channels)
        self.PWConv = nn.Conv2d(in_channels*3, out_channels, kernel_size=1, stride=1, padding=0)

    def forward(self, x):
        x3 = self.DWConv3(x)
        x5 = self.DWConv5(x)
        x7 = self.DWConv7(x)
        x_concat = torch.cat((x3, x5, x7), dim=1)  # 将三个不同感受野得到的特征图在通道维度上进行拼接
        out = self.PWConv(x_concat)  # 这里使用1×1卷积进行不同尺度特征的融合，同时调整输出的通道数
        return out
```

## 保留注意力计算过程

```python
class Spatial_Attention(nn.Module):
    # 这里通过对输入特征图在通道维度上进行最大池化和平均池化，得到空间注意力图
    def __init__(self, kernel_size=7):
        super().__init__()
        self.conv = nn.Conv2d(2, 1, kernel_size=kernel_size, stride=1, padding=kernel_size//2)
        self.Sigmoid = nn.Sigmoid()

    def forward(self, x):
        x_avg = torch.mean(x, dim=1, keepdim=True)  # 在通道维度上进行平均池化，保留整体的特征信息
        x_max = torch.max(x, dim=1, keepdim=True).values  # 最大池化用于保留响应较强的特征
        x_concat = torch.cat((x_avg, x_max), dim=1)  # 这里拼接之后得到的特征图的通道数为2
        attention = self.conv(x_concat)  # 通过卷积提取空间上下文信息，并将通道数调整为1
        attention = self.Sigmoid(attention)  # 将注意力权重归一化到[0,1]范围内
        out = x * attention  # 将得到的空间注意力图与原来的特征图进行逐元素相乘
        return out
```

## 总模块串联前两个子模块

```python
class MSSA(nn.Module):
    def __init__(self, in_channels, out_channels, kernel_size=7):
        super().__init__()
        self.feature_extraction = Multi_Scale_Feature_Extraction(in_channels, out_channels)
        self.spatial_attention = Spatial_Attention(kernel_size)

    def forward(self, x):
        feature_extraction = self.feature_extraction(x)
        spatial_attention = self.spatial_attention(feature_extraction)
        out = feature_extraction + spatial_attention  # 这里添加了一个残差连接，用于保留原来的多尺度特征信息
        return out
```
