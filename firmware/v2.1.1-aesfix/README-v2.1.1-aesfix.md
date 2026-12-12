# v2.1.1-aesfix

AlphaPi One S 4合1 固件的卡死修复版，基于上游 v2.1.1 源码，仅改动 ESP32-S2 的 mbedTLS/TWDT 配置后重新编译 app。固件内部 build 标识仍为 `v2.1.1`，本 Tag 用于区分修复版。

## 完整刷机包（推荐）

下载 [AlphaPi-OneS-v2.1.1-aesfix-Complete-Flash-Package.zip](https://github.com/ql4321/AlphaPi-OneS-4in1/releases/download/v2.1.1-aesfix/AlphaPi-OneS-v2.1.1-aesfix-Complete-Flash-Package.zip)，解压后进入 `ones-v2.1.1-aesfix-release/` 目录，即可看到全部固件和刷机工具。

- 大小：6,839,507 字节
- MD5：`cbde7ceadb8acdefd4b080fb1aefff84`
- SHA256：`6c4c254fe22f3bab0a095d7c283c7d329b5e0693d094014aa387e3f315b5c055`
- 校验：`python flash_cli.py --check-only`

## 修复的问题

与小智语音对话时整机随机卡死（屏幕停住、声音停止、HTTP `/status` 无响应，不会自动恢复），插拔 USB 也容易触发。上游 issue #3 定位为：UDP 音频包使用 AES-CTR 解密时走 ESP32-S2 硬件 AES + crypto DMA，DMA 偶发不产生 inlink EOF；IDF 的 `esp_aes_wait_dma_done()` 是 `while(1)` 忙等且无超时，长期持有 AES/SHA 共用的 crypto 锁，单核上其他低优先级任务（音频、LVGL、HTTP、IDLE）全部被饿死。

## 本版改动

- `CONFIG_MBEDTLS_HARDWARE_AES=n`：改用软件 AES，彻底绕开 AES-DMA。音频数据每秒只有几 KB，软件解密开销可忽略。
- `CONFIG_ESP_TASK_WDT_PANIC=y`、`CONFIG_ESP_TASK_WDT_TIMEOUT_S=20`：未来若再出现类似饿死，20 秒后自动重启，而不是永久卡死。
- 硬件 GCM 依赖硬件 AES，随之自动关闭。
- 源码改动仅涉及 `ones.defaults` 和 `sdkconfig`；bootloader、分区表、assets、NVS 布局均未变。

## 刷机

已有兼容分区设备推荐**只刷 app**，可保留 Wi-Fi、绑定、电台和本地存储：

```
python flash_cli.py --mode app --port COM20
```

若需要清空配置，可刷整片镜像：

```
python flash_cli.py --mode full --port COM20
```

Windows 也可直接运行 `flash_app.cmd --port COM20` 或 `flash_full.cmd --port COM20`。详细分区地址和注意事项见 `刷机说明.txt`。

部分 One S 板子的 USB 串口不支持 esptool stub 模式；若提示 `Failed to start stub flasher`，请使用 `--no-stub` 或按住 BOOT 进入下载模式后再刷。刷完请手动 OFF → ON，只拔 USB 不一定会重启。

## 校验

- `manifest.json`：文件大小、MD5、SHA256 与分区布局。
- `sha256sums.txt`：所有发布文件的 SHA256。
- `python flash_cli.py --check-only`：仅校验本地文件，不打开串口。

## 验证状态

已在本机设备刷入修复版 app，确认正常开机显示桌面。上游作者在该配置下连续对话约 8 分钟、多次插拔 USB 无卡死，解码错误 0、丢帧 0。本发布包未做更长期实机验证，请自行观察稳定性；若仍出现冻结，现在应在约 20 秒后自动重启而不是永久卡住。

需要回退时，把原版 `AlphaPi-OneS-v2.1.1.bin` 同样刷到 `0x20000` 即可，配置不会丢。
