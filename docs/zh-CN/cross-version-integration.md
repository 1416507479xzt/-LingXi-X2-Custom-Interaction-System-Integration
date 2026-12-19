# 跨版本接入与比赛现场连接修正

2026-12-19更新：实验室机器人升级Agi v1.1.5后，修复了Python消息包可导入但原生ROS类型支持无法加载的问题，用户确认整体功能和反馈网页正常。详见[本轮修复记录](2026-12-19-native-library-fix.md)。最新部署命令以仓库README为准。

本次以2026-12-05/06实际部署为依据。目标是减少版本标记、环境目录及麦流差异造成的手动修改，不承诺所有历史和未来SDK均已验收。[部署主流程](../../README.md)。

## 已实现的调整

| 现场问题 | 当前处理 | 保留的边界 |
|---|---|---|
| SDK文件标记0.0.0导致拒绝 | SDK标签只作记录，未知/缺失标签进入能力检查 | 必需消息类型和字段缺失仍拒绝，不修改原生version |
| install环境脚本不存在 | 先使用已预加载ROS，否则自动加载设备已有环境/匹配预编译消息目录 | 多ROS环境或不同设备入口可显式指定，不安装系统包或覆盖SDK |
| 按版本选到错误麦流 | 默认观察实际VAD，1秒发现窗口内只有一个流才选择；首次音频有界缓存并回放给ASR | 多路不猜，同一音频话题多个发布端也拒绝混接；缓存上限128000字节/256帧，无音频最多等待30秒（可配置5..120） |
| 只有get-app配置、实际Agent未运行 | status/ensure/restart按真实PID判定；重启后最多一次显式start | 未确认旧PID退出时不继续，不调用stop-all/kill，不修改原生守护 |
| EOF/BAD_RECORD_MAC | ASR和两种TTS共用证书校验开启的TLS1.2连接 | TLS临时方案已现场成功；本次正式代码组合仍待新一轮真机验收 |
| 临时握手断连 | 连接建立前默认最多重试2次，退避0.5/1秒，总预算15秒 | 401/403/429、证书验证失败不重试；音频上传/播报开始后不重放，动作永不按网络重试 |
| SDK响应拼写及头部差异 | 兼容reponse/response包装、已知header/request时间戳布局；play_timestamp仅在存在时赋值 | 新增字段可保留默认值，改变语义或未知布局需适配，不猜动作字段 |
| 长命令漏开动作 | 统一入口包含完整参数，ZIP/容器使用同一入口；有Windows SSH包装 | 完整模式缺必要表现接口停止，用户显式--allow-partial才降级 |
| 旧测试与素材依赖 | 更新已采用的“您好，我在呢”问候断言，使用临时合成WAV测试加载和完整播放 | 未改变业务对话或伪造生产录音，保留缺文件回退测试 |

## 启动与状态

PC2项目目录：

```bash
bash scripts/robot_interaction_mode.sh only_voice
bash scripts/start_robot_agent.sh --confirm-only-voice
```

第一条显式设置原生模式，再经PC3重启交互Agent；需要输入PC3密码。第二条不会自行修改原生模式，确认标志仍由操作者对实际情况负责。程序目前没有跨SDK可靠的only_voice只读查询，不能声称自动证明了模式已切换。

若仅需语音或已知麦流，可显式选择：

```bash
bash scripts/start_robot_agent.sh --confirm-only-voice --voice-only --mic-stream-id 1
```

新统一入口的auto会忽略旧会话遗留的X2_AUDIO_PROFILE_OVERRIDE；旧run_robot_agent.py长命令仍保留显式配置覆盖兼容。SDK标签相同也不保证麦流相同。

## 原生Agent状态

在PC2项目目录执行，状态只读；ensure只在没有Agent时启动一次，不停止现有进程：

```bash
ssh -T agi@10.0.1.42 'bash -s -- status' < scripts/native_agent_control.sh
ssh -T agi@10.0.1.42 'bash -s -- ensure' < scripts/native_agent_control.sh
```

restart明确执行一次停止，等待旧PID消失；若出现自动拉起的新PID则不重复启动，旧PID仍在/停止超时则报错退出。start返回错误时只核对是否确有进程，最终是否能收音仍由PC2音频观察证明。进程名称Agent是本次已测设备的管理约定，若设备改名需新的状态适配器，不能据此宣称跨所有系统自动管理。

## TLS与网络

DOUBAO_SPEECH_TLS默认为1.2，证书校验及主机名校验始终开启；auto允许TLS1.2及以上协商，不启用TLS1.0/1.1。DOUBAO_SPEECH_CONNECT_RETRIES为0..3（默认2），总握手预算15秒。只在建立连接前重试EOF、网络和部分5xx错误，取消任务立即传播，不重放已经发送的语音。明文ws只允许本机回环协议模拟器，公网服务必须wss。

12月6日收音/普通HTTPS正常，ASR握手连续EOF，独立测试出现BAD_RECORD_MAC；临时TLS1.2完整启动后用户报告成功。这证明该临时连接策略在当时有效，不能断言具体根因一定是TLS1.3、OpenSSL或运营商。默认TLS1.2也不能保证服务中断、账号额度不足时自动恢复。

## 依赖与容器

默认交付仍为Linux aarch64/Python3.10。包中新增python_version和architecture元数据，运行时对照真实解释器/架构；旧包默认按3.10/aarch64校验。源码部署允许Python3.10及以上，但还必须能导入对应ROS/SDK二进制。环境加载不等于ABI兼容。

其他目标必须在开发电脑使用独立wheel目录构建，例如：

```powershell
python scripts/build_v1_handoff.py --download-wheels --python-version 3.11 --architecture aarch64 --wheelhouse .robot-wheelhouse-cp311-aarch64 --output dist/x2_py311_handoff
```

生成文件名为eldercare_x2_aarch64_py311.zip，上传/解压时相应使用该文件名。该选项只负责匹配应用依赖ABI，不会把不支持Python3.11的ROS/SDK变为兼容。依赖仓库没有对应wheel时构建会停止。

官方v1.2.0起PC2要求容器内构建运行，v1.1.0支持容器模式，旧v1.0.0现场使用ZIP。依据[官方版本记录](https://x2-aimdk.agibot.com/zh-cn/latest/changelog.html)与[开发模式](https://x2-aimdk.agibot.com/zh-cn/latest/quick_start/prerequisites.html)选择，不自行安装/解禁Docker。容器通过只读挂载匹配SDK，复用TLS、音频发现和完整启动；旧镜像不随源码自动改变。镜像每次构建以提交号标记、核对运行源码摘要，并通过Actions发布候选；本次容器真机验证尚未完成。

## 能力报告和未覆盖情况

```bash
source scripts/bootstrap_robot_env.sh
python3 scripts/robot_capabilities.py
```

只列SDK标记、Python/CPU、已安装消息字段及ROS话题/服务，不录音、不读取Key、不写模式/动作。缺少ProcessedAudioOutput时不会把原始AudioCapture直接当作16k单声道VAD；这种SDK需要新增有明确采样率、通道、VAD语义的输入适配器。话题改名可按相同消息类型发现，也可用X2_AUDIO_INPUT_TOPIC明确指定；同名但语义变化仍需实际适配。

现有动作前的稳定站立、控制权、8秒间隔和音频焦点约束保持。完整功能未齐全时不能声称全功能兼容；--allow-partial会打印降级能力。只有实际完成语音、表情、动作、反馈及退出恢复验收，才能加入已验证清单。

## 验证分层

- 现场证据：此前两个环境的完整功能确认、12月6日临时TLS1.2启动成功。
- 本地回归：TLS策略/证书、受限重试/不重放、麦流缓存/歧义、ABI/消息布局、统一入口，以及原生启停模拟。退出入口增加受控SIGINT取消，等待异步清理后恢复原信号处理器，避免在SSL回调中直接抛KeyboardInterrupt；仍保留焦点释放确认，不把中断处理等同于硬件释放必然成功。
- 待真机：本次正式代码的新整包、自动麦流与模式管理脚本在更多设备的行为、容器整包及其他ABI目标。

兼容清单按能力和证据更新，不将“能导入模块”“有话题”或“服务accepted”当作完整运行验收。

本次本地全量执行434项，无失败或错误，3项按环境跳过；后续补充的模式响应和输入错误传播用例也已独立通过。Windows开发环境中的代理变量在离线回归进程内清除，避免测试通过开发代理访问网络；没有修改用户的系统代理或机器人网络。Bash、PowerShell代码块、Python3.10语法、YAML及离线包清单另行核对。
