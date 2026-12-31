# Linux 7.4

[上游标签 v7.4](https://github.com/torvalds/linux/tree/87b69755cfd30f028f8f8822a7f1ea88036f7d88) 对应的 kernel.org 源码包。构建脚本会按顺序拼接分卷并验证 SHA-256。源码包内含 COPYING 和 LICENSES。

```bash
cat linux-7.4.tar.xz.?? > linux-7.4.tar.xz
echo '59e4a4492710120c2bbbb4308a230137d40e5c3addfda656ef443153f02c5db6  linux-7.4.tar.xz' | sha256sum -c -
tar xf linux-7.4.tar.xz
```
