# 中南大学智慧学工自动住宿打卡

基于 Playwright 模拟微信手机端与宿舍定位，在 GitHub Actions 上每天北京时间 20:15 自动完成登录与打卡。

## 使用步骤

1. 在 GitHub 上新建一个 **Private（私有）** 仓库，把本文件夹里的全部文件（包括隐藏目录 `.github`）上传上去。
2. 打开仓库的 **Settings -> Secrets and variables -> Actions -> New repository secret**，添加两个密钥：
   - `CSU_USERNAME`：你的学号
   - `CSU_PASSWORD`：统一身份认证密码
3. 打开仓库顶部的 **Actions** 标签页，点左侧 **CSU Auto Check-in**，再点右上角 **Run workflow** 手动触发一次测试：
   - 白天测试时，日志输出 `当前按钮状态: 暂不可打卡` 就说明自动登录和跳转全部通了。
   - 晚上 `20:00 - 23:30` 之间跑一次，确认输出 `打卡成功！状态已更新为: 今日已打卡`。
4. 如果运行失败，可以在这次 Action 运行页面的 **Artifacts** 里下载 `error-screenshot` 查看卡在了哪一步。
