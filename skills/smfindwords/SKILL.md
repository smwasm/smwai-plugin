---
name: smfindwords
description: Go through the directory in parameter, read each image and extract English words from the image, collect these words to save them a .txt file.
license: Complete terms in LICENSE.txt
---

# find words in images

## When to use

Use this skill when:
- Extract English words from image files and save them to text files

## Workflow

1. Go through the directory in parameter, list each image file 
   while reading and handling each image. 
2. Extract English words from the image, excluding words whose length is less than 3. 
   The extracting procedure is not done locally by local programs.   
   And noun or verb are adjusted to their original forms.   
   如果是人名地名第一个字母要大写，缩写的专有名词要保持原来的全大写。 
   在每行单词的后面还要查出最符合上下文的中文解释。
3. Save these words to a text file, the file name is 'raw/<image name 不带后缀名>.txt'.   
   A word occupies a line and these words are in ascending order.
   中间生成的临时目录放在 /tmp/smwai 下。

## Output

Provide:

1. The text file list with word numbers.
