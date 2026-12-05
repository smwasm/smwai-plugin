---
name: smwasm
description: According to description of methods of smwasm, find which methods are suitable to the purpose of the application.
license: Complete terms in LICENSE.txt
---

# smwasm pick method

## When to use

Use this skill when:
- User wants to find a method of smwasm to meet the requirement

## Workflow

1. 如果没有 SMW_NATIVE_DOWNLOAD 定义或它的值为空则采用缺省值 '/opt/smwasm/native' 当作环境变量的值，
   Display the directory of $SMW_NATIVE_DOWNLOAD/md  
2. Read description of methods of smwasm from directory $SMW_NATIVE_DOWNLOAD/md  
3. Check Rust edition  

## Output

Provide:

1. json text of the method
