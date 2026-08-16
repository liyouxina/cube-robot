#!/usr/bin/env python3
"""
FreeCAD 宏脚本：导出整机装配 STEP

用法（在 FreeCAD 中）：
  1. 安装 FreeCAD 1.0 或更高版本
  2. 菜单 → 宏 → 执行宏 → 选择本文件
  或命令行：
     freecadcmd export_assembly_step.py

输出：与本脚本同目录下的 魔方机器人-整机装配.step
"""

import os
import sys

# FreeCAD 宏运行时会注入 FreeCAD 模块
try:
    import FreeCAD as App
    import Import
    import Part
except ImportError:
    print("请在 FreeCAD 内运行本脚本，或使用: freecadcmd export_assembly_step.py")
    sys.exit(1)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CAD_DIR = os.path.join(SCRIPT_DIR, "..", "CAD设计文件_同步带传动版本")
ASSEMBLY_FCSTD = os.path.join(CAD_DIR, "整机装配图.FCStd")
OUTPUT_STEP = os.path.join(SCRIPT_DIR, "魔方机器人-整机装配.step")

# 仅导出这些实体零件的 STEP（标准件/电机可省略以减小文件）
PART_FILES = [
    "魔方机器人--42电机固定座--左侧.FCStd",
    "魔方机器人--42电机固定座.FCStd",
    "魔方机器人--手指.FCStd",
    "魔方机器人--齿条.FCStd",
    "魔方机器人--旋转臂顶盖.FCStd",
    "魔方机器人--旋转臂底部.FCStd",
    "魔方机器人--底座.FCStd",
    "魔方机器人--ESP32摄像头支架.FCStd",
]


def export_single_fcstd(path, label):
    doc = App.openDocument(path)
    objs = [o for o in doc.Objects if hasattr(o, "Shape") and o.Shape.isValid()]
    if not objs:
        App.closeDocument(doc.Name)
        return None
    compound = Part.makeCompound([o.Shape for o in objs])
    App.closeDocument(doc.Name)
    return compound, label


def main():
    if os.path.isfile(ASSEMBLY_FCSTD):
        print(f"打开总装配: {ASSEMBLY_FCSTD}")
        doc = App.openDocument(ASSEMBLY_FCSTD)
        shapes = []
        for obj in doc.Objects:
            if hasattr(obj, "Shape") and obj.Shape.isValid() and obj.Shape.Volume > 0:
                shapes.append(obj.Shape)
        if shapes:
            compound = Part.makeCompound(shapes)
            compound.exportStep(OUTPUT_STEP)
            print(f"已导出: {OUTPUT_STEP}")
            App.closeDocument(doc.Name)
            return

    # 回退：合并各零件 FCStd
    print("未找到总装配或导出失败，尝试合并各零件...")
    compounds = []
    for name in PART_FILES:
        path = os.path.join(CAD_DIR, name)
        if not os.path.isfile(path):
            print(f"  跳过（不存在）: {name}")
            continue
        result = export_single_fcstd(path, name)
        if result:
            compounds.append(result[0])
            print(f"  已加载: {name}")

    if not compounds:
        print("错误：没有可导出的零件")
        sys.exit(1)

    assembly = Part.makeCompound(compounds)
    assembly.exportStep(OUTPUT_STEP)
    print(f"已导出合并装配: {OUTPUT_STEP}")


if __name__ == "__main__":
    main()
