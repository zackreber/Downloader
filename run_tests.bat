@echo off  
set PYTHON=C:\Users\Zack\AppData\Local\Programs\Python\Python312\python.exe  
%PYTHON% -m pytest %~dp0tests -v --tb=short 
