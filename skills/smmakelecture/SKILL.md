---
name: smmakelecture
description: 根据指定目录下的课程图片，做出讲课用的 ppt
license: Complete terms in LICENSE.txt
---

# make lecture pdf

## When to use

Use this skill when:
- 根据指定目录下的课程图片，做出讲课用的 ppt

## Workflow

1. 遍历指定目录下的课程图片.   
2. 做出内容汇总，把课程重点放在前面指明。
3. ppt 里尽量使用课程图片(不是整页图, 是截取了每页教材里的插图)。
   ppt 不要用本地程序生成，而应该由远程大模型生成。
4. 生成的 ppt 放在 /tmp/smwai 下，文件名 lecture.ppt 。

## Output

Provide:

1. 生成一个 ppt 文件。
