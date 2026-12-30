# 9f93c5f8 QA 补充：B2-MED 重入完整性残口，HOLD

**最终意见：HOLD_CORRECTIONS_REQUIRED。先前QA对9f93c5f8的unsigned整体接受已被B2-MED重入反例限定，不再作为sign/freeze依据。** 唯一静态阻断是acceptance_result在repr/encode保护后通过可变模块全局hashlib计算digest；exact sink仍拒绝，当前1301无已触发假PASS。原报告不改。

源码：exact9f93 tools/validate_contract_v2.py acceptance_result约29–39。repr及UTF-8 backslashreplace encode在try/BaseException内；随后digest=hashlib.sha256(encoded).hexdigest()在保护外，并以模块全局hashlib查找。

QA隔离进程实际对抗，finally恢复v.hashlib并确认globals_restored=true：

- A：恶意__repr__在返回benign前把validator.hashlib替换为sha256抛KeyboardInterrupt的假模块；acceptance_result实际直接抛KeyboardInterrupt，未返回固定REJECTED_BAD_VALUE:NON_BOOLEAN:64hex。应sink=False且无异常逃逸。
- B：恶意__repr__替换validator.hashlib为hexdigest返回ACCEPT_OK的假hasher；实际observed=REJECTED_BAD_VALUE:NON_BOOLEAN:ACCEPT_OK，exact sink=False但拒绝文本含ACCEPT_OK marker，违反恒定无marker声明；并非oracle接受或现有1301假PASS。

修法：进入外部对象代码前绑定模块加载时native digest callable，repr/encode/digest/hex shape均纳入BaseException保护；非法digest回退预计算固定占位digest且不输出attacker值。补A/B direct回归。静态helper不能防任意并发篡改validator模块/函数，生产信任由受保护组件边界承担。

非阻断：exact ContractError参数__str__抛KeyboardInterrupt时negative_exception_observation仍可能逃逸，但当前内部调用只传普通字符串。旧production_implementation_start.semantic_projection_sha256=6a7…为遗留兼容锚；current r2 pin及实际gate为3bb6c009786f97f498cb55d12a0b2a2b6cd91346a9928f96fbf4e72a17497a60，未发现当前gate误用旧锚。

9f93对象/N/六文件、三归档、projection102/596410/3bb6…、strict1301、85、369+932、历史及41/4/7正项保留；helper修复后按新候选重派生覆盖。四runtime gaps/七BLOCKED及真实Windows/OS/新runtime93仍待授权runtime，cfc41P/45F/7B不继承，不签不freeze不迁runtime。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-9f93c5f8-b2-addendum.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-9f93c5f8-b2-addendum.json)。
