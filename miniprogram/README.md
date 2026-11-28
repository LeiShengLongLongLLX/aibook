# AIBook 微信小程序

使用 uni-app Vue 3 编译为微信小程序。员工和管理员共用网页版的 AIBook 账号、FastAPI 接口和预约数据。

0.2.0 对齐 `/home/nuaa/aibook-qw/web/` 的侧栏、个人菜单和页面布局。手机上的侧栏以抽屉方式打开。

## 在远程服务器编译

```bash
cd /home/nuaa/aibook-qw/miniprogram
npm ci
npm run build:mp-weixin
```

没有安装 Node 时，可以使用服务器已有的 `node:20-alpine` 镜像。

```bash
docker run --rm --user "$(id -u):$(id -g)" -e npm_config_cache=/app/.npm-cache \
  -v /home/nuaa/aibook-qw/miniprogram:/app -w /app node:20-alpine \
  sh -c 'npm ci && npm run build:mp-weixin'
```

## 在微信开发者工具打开

导入编译目录 `dist/build/mp-weixin`。没有小程序 AppID 时，使用无 AppID 的开发工具调试。开发版接口默认是 `http://10.4.22.230`，需要从能访问该内网地址的电脑运行。开发包中的域名校验设置只用于本地调试。

后续可通过 `.env.local` 设置 `VITE_AIBOOK_API_BASE` 和 `AIBOOK_WECHAT_APPID`。使用实际 AppID 编译时，接口需要使用 HTTPS，并在微信公众平台配置请求合法域名。

## 页面和功能

- 登录、注册、个人资料、头像和修改密码。个人中心按基本资料和修改密码分栏。
- 对话助手、模型选择、聊天记录、预约推荐和确认。
- 会议室筛选、查询空闲、表单预约、查看和取消个人预约。
- 管理会议室、管理图片、从微信聊天选择资料并导入、占用日历。会议室管理分为新增和列表两栏。
- 用户列表、注册记录和角色变更记录。操作权限继续由后端判定。
