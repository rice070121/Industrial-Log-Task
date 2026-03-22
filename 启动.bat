@echo off
chcp 65001 >nul
cd /d "D:\AI编程项目\Industrial-Log-Task"
echo 正在启动机床日志翻译系统...
streamlit run streamlit_app.py
pause
