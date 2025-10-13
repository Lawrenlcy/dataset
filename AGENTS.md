**对话开始前,判断当前系统环境,如果是`windows`系统,则先执行如下指令,在进行其他操作:**

   [Console]::InputEncoding  = [Text.UTF8Encoding]::new($false)
   [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
   chcp 65001 > $null```

   每次执行任务时，一步一步来，不要一次性执行太多