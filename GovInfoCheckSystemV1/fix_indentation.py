#!/usr/bin/env python3
"""
修复Python文件的缩进问题
"""
import sys
import os


def fix_indentation(file_path):
    """
    修复文件的缩进，将所有缩进转换为4个空格
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # 修复缩进
        fixed_lines = []
        for i, line in enumerate(lines):
            # 保留空行
            if not line.strip():
                fixed_lines.append(line)
                continue
                
            # 计算原始缩进
            leading_whitespace = len(line) - len(line.lstrip())
            leading_spaces = sum(1 for c in line[:leading_whitespace] if c == ' ')
            leading_tabs = sum(1 for c in line[:leading_whitespace] if c == '\t')
            
            # 转换为4个空格的缩进
            total_spaces = leading_spaces + leading_tabs * 4
            new_indent = ' ' * total_spaces
            fixed_line = new_indent + line.lstrip()
            fixed_lines.append(fixed_line)
            
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(fixed_lines)
            
        print(f"成功修复 {file_path} 的缩进问题")
        return True
        
    except Exception as e:
        print(f"修复文件 {file_path} 时出错: {e}")
        return False


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("用法: python fix_indentation.py <file_path>")
        sys.exit(1)
    
    file_path = sys.argv[1]
    if not os.path.exists(file_path):
        print(f"文件 {file_path} 不存在")
        sys.exit(1)
    
    fix_indentation(file_path)
