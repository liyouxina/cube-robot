#!/bin/bash
# 将机加工所需文件打包为 zip，方便发给 CNC 厂
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/机加工交付包/魔方机器人-CNC加工包.zip"
PKG="$ROOT/机加工交付包"

cd "$ROOT"
zip -r "$OUT" \
  "STEP模型文件_同步带传动版本_CNC加工/" \
  "STL模型文件_同步带版本_3D打印/" \
  "机加工交付包/机加工清单.md" \
  "机加工交付包/export_assembly_step.py" \
  "../img/belt.png" \
  "../img/robot1.jpg" \
  "../img/robot2.jpg" \
  -x "*.DS_Store"

echo "已生成: $OUT"
echo "文件大小: $(du -h "$OUT" | cut -f1)"
echo ""
echo "请将 zip 发给加工厂，并说明："
echo "  - CNC 件看 STEP 文件夹"
echo "  - 底座/摄像头支架为 3D 打印 STL"
echo "  - 详细要求见 机加工清单.md"
