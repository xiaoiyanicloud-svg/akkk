# PostgreSQL 16 和 Nginx 本地隔离验收

本目录只配合回环合成环境使用。项目名为 `akkk_r03_20261228`，主库名为 `akkk_acceptance`，恢复库名为 `akkk_restored`。两者都在专用容器中。应用和数据库仅连 Docker 内网，只有 Nginx 绑定 `127.0.0.1:18443`。不要复用业务卷、环境文件或账号。不要将测试证书安装到系统信任库。

## 复查现有环境

从仓库根目录使用 PowerShell。只读回查不创建新商家，测试身份登录会产生会话。所用 Python、Playwright、双端依赖及 L 批合成样例均复用本机现有验收资产。需要保留 `output/platform-l3-20261228/lab`、`output/commercial-20261228/lab/node_modules` 以及 `output/platform-l-20261228/independent-review` 中的 review_api、review_flow、checks_guide、checks_q7 四个模块。

```powershell
$lab = 'output/environment-20261228'
$py = 'output/platform-l3-20261228/lab/backend/.venv/Scripts/python.exe'
$stack = @('--context','desktop-linux','compose','--env-file',"$lab/private/compose.env",'-p','akkk_r03_20261228','-f','deploy/acceptance/compose.yaml','-f','deploy/acceptance/media.yaml')
docker @stack ps
docker @stack exec -T proxy nginx -t
& $py -B -X utf8 deploy/acceptance/verify.py edge read
node deploy/acceptance/browser.cjs
```

`verify.py` 校验本机证书、域名与端口，禁用系统代理。证书有效期 14 天。浏览器只放行四个本机域，使用独立上下文忽略自签信任提示。商家入口为 `https://admin.localhost:18443/guides`，运营为 `https://ops.localhost:18443/internal/`。本机临时商家用户名由 private/state.json 的 prefix 加 owner 组成，口令取 private/credentials.json 的 owner 字段。不得发送这些文件。仅停止本次项目用 `docker @stack --profile restore stop`，保留卷。恢复主环境用 `docker @stack up -d --no-build --pull never --wait pgcheck api proxy`。

## 在全新隔离项目中重做

以下操作会写合成数据。已有项目请先确认其归属，避免复用已有数据或覆盖回执。仅在全新的项目和全新的输出目录中从头执行。不要把现有环境的 private 文件拷到其他机器。

1. 在本地 Docker Desktop 上执行 `docker desktop start`。按上节定义变量。执行 `& $py -B -X utf8 deploy/acceptance/prepare.py` 生成白名单后端目录、随机凭据、测试证书与两份代理配置。执行 `./deploy/acceptance/build-web.ps1` 生成双端分域构建。Windows 需要可用的 OpenSSL、Node 和本机依赖。
2. 以 `docker @stack build api` 和 `docker @stack up -d --wait pgcheck api proxy` 启动。构建可下载 Dockerfile 声明的依赖。运行期不配置模型或通知凭据。http.yaml 仅用于先行 HTTP 验证，对应镜像没有视频转码组件。正常复验使用 media.yaml 与 local.Dockerfile，安装固定版本 imageio-ffmpeg 的预编译程序。原 backend/Dockerfile 依赖的 Debian 软件源本次返回 502，未完成该镜像的验收。
3. 执行 `& $py -B -X utf8 deploy/acceptance/verify.py edge pair traffic`，再执行 `& $py -B -X utf8 deploy/acceptance/events.py` 和 `& $py -B -X utf8 deploy/acceptance/race.py`。pair 创建两家合成商户并保存最新回执，traffic 要求当前测试 IP 的上传额度未使用。单次跑完即耗尽测试 IP 的小时额度。restart 项在重启原 API 后、会话到期前核对状态。生产模式与新版指南签发始终关闭。可用以下命令另测短片转码。

```powershell
docker @stack exec -T api ffmpeg -v error -f lavfi -i color=c=gray:s=128x96:r=8 -t 1 -c:v mpeg4 /tmp/synthetic.mov
docker @stack cp api:/tmp/synthetic.mov "$lab/lab/synthetic.mov"
& $py -B -X utf8 deploy/acceptance/media.py
```

4. 下列命令只在第一次停写演练时执行。每步必须成功后再继续。已有同名归档、恢复库或恢复目录会拒绝覆盖。数据库先还原，随后验证私有卷。切换时必须显式切换 Nginx 上游。禁止将恢复库接给原卷。

```powershell
docker @stack stop proxy api
docker @stack cp deploy/acceptance/archive.sh pgcheck:/tmp/acceptance.sh
docker @stack exec -T pgcheck sh /tmp/acceptance.sh
docker @stack cp pgcheck:/var/lib/postgresql/acceptance-backup "$lab/private/archive"
docker @stack --profile restore run --rm --no-deps snapshot
$recovery = $stack + @('-f','deploy/acceptance/restore.yaml','--profile','restore')
docker @recovery up -d --wait --no-deps --no-build restored
docker @recovery up -d --no-deps --no-build proxy
& $py -B -X utf8 deploy/acceptance/verify.py edge recovered
foreach ($probe in 'limits','migration') {
    docker @recovery cp "deploy/acceptance/$probe.py" "restored:/tmp/$probe.py"
    docker @recovery exec -T -e PYTHONPATH=/app restored python "/tmp/$probe.py"
}
docker @recovery stop proxy restored
docker @stack up -d --wait --no-build api proxy
& $py -B -X utf8 deploy/acceptance/verify.py read
```

limits 仅调用共享额度函数。migration 在同一合成 PG 容器里新建随机名称的独立旧五表库。archive.sh 用逻辑行摘要检查等价，不能证明跨主机容灾、生产恢复时长或真实样贴扫描。日志和截图见[本机报告](../../output/environment-20261228/README.md)。
