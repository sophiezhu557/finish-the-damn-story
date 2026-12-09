#!/bin/zsh
cd "${0:A:h}"
if command -v python3 >/dev/null 2>&1; then
  python3 launch.py
  result=$?
else
  print "未找到 Python 3，无法启动写完助手。"
  result=1
fi
if (( result != 0 )); then
  print "启动未完成。请保留上方错误信息。按回车关闭窗口。"
  read -r
fi
