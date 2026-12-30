# a862c4c3 SR/F 返工 unsigned candidate 独立复核

**最终意见：HOLD_CORRECTIONS_REQUIRED（仅交付 ZIP 构造可复现性证据）。** a862c4c3638819d151955b5602e58e1e7e220066 的 SR-01–04、strict/F1–F4、projection、严格1269自测、标签和覆盖语义通过独立复核；未发现剩余静态 oracle P0。但 QA 按交付 prefix 用 git -c core.autocrlf=false archive --format=zip 重打的 ZIP SHA 与 worker/delivery 声称不一致，说明交付 ZIP 的构造方式未被精确记录或并非该命令；在 freeze 前须修正 archive provenance/重建命令，不能把不同字节称作同一 Git archive 复现。

QA起点3a70435 clean；commit/tree7e05fc4627e9fd5c01871b14600159db3b91e46c/唯一父0150/N；相对0150恰5允许文件，相对5b65六含renderer；无runtime/tests/v1/历史修改，候选 clean、unsigned pending。

独立重打prefixed tar3,276,800/256604f1b725f509b3a5c7b0ad8f86673cf7799d5b2b951c73ab9493b6b4df3b、raw tar3,276,800/c02a4b421350aa2d0d3d6a7d3abafd842bf12262a75edb6417361024be559939，均正确。交付 ZIP实际75522185c0db11537a05b730efa94c4aae634a2a6b41d6ab39a6b905ec08b6d5；QA从精确commit和记录prefix重打得到e31dd7d318f3435b80dff3d6af68521afa1f92b7692dd2aedc39ed95f3f14c06。两者条目结构不同：QA Git ZIP首项root后直接.gitignore/README；delivered ZIP显式先列root、docs/、docs/phase0/。交付ZIP hash本身真实，但非文档中git archive命令的字节复现；不得称完全相同。应记录实际打包命令/工具、为何增加显式目录且文件payload仍等于Git，或以唯一可复现命令重建。其余 ZIP安全/blob内容本轮未全量深审，不冒称PASS。

TAR已安全解包；独立projection重算102keys/589943bytes/5459f4ed03ee8c526b61ee0dcf132631f866a3a1003ecb473f5e04c2e379a16b，父0150旧102/581721/6a7b不混；v1 raw46858/3b1577不改。隔离foo工具实跑renderer --check rc0两docs匹配；validator rc0输出新projection/14-46-230-142/v1 canonical LF/MARKDOWN_REPRODUCIBLE_OK；strict自测rc0/1269 PASS。

实际stdout独立统计：1269 unique全PASS，empty expected0，expected未命中0，NO_EXCEPTION0，UNEXPECTED0，REJECTED_BAD_ACCEPT0；337行逐行IN_MEMORY_CONTRACT_ORACLE_ONLY，932 run-level；sorted-newline名称SHA=b67badf9bf4b52f5fe3102cc86384fdc739f33faa43d9ba924f3e01a438d3702。完整集合：0150 retained1242/new27/absent0；99d1074/195/19；b966957/312/14；f0f881/388/80；5b65845/424/15，均1269。f87a/589c/012仅参考worker未独立日志；历史1052口径不改。

## SR/F/覆盖

- **SR-01 PASS静态。** 定向日志：PREPARED live actual_key+empty拒；staged exact+final absent正例；live final缺exact observation拒；temp+final共存拒；abort仅absence。源码return states与新负例真实PASS，无REJECTED_BAD_ACCEPT。
- **SR-02 PASS静态。** deterministic planned commitment V1 bytes重建；staged/visible final/KEY_COMMITTED/COMMITMENT_WRITE_PENDING四阶段分别错length/SHA共8条定向拒；正walk通过，错计划在不可逆发布前拒。
- **SR-03 PASS静态。** CREATE-specific raw-first ROLLBACK_REQUIRED七步及ROLLED_BACK absent正例，residual new pending reshape拒；旧absent→新pair删除可表示。
- **SR-04 PASS静态。** popen_possible_after_crash=true保留planned pending进入forward-only OUTCOME_UNKNOWN；exact forward PAIR_COMMITTED正例；true+NOT_REQUESTED、CREATE rollback、unknown后rollback拒，schema closed bad_all。
- **F1 PASS。** acceptance_result/ok仅None/True成功；False/0/字符串/object编码REJECTED_BAD_ACCEPT并真实FAIL；1269输出0 rejected bad accept。父0150旧日志独立确认1240/1242及exact两ACCEPT_OK:False；当前严格helper不再放行。
- **F2 PASS。** oracle_bootstrap_expected_artifacts改私有_test_only_*，调用点同步；authority/expected参数扫描不再以substr假PASS。
- **F3 PASS。** device_ref current→intent current→manifest→pending/locator/tombstone、committed pointer不可变/planned raw-pin替换文案统一。
- **F4 PASS/model/runtime边界。** locks_ok=False与confirmation direct negatives在；flush/short-write/kill/power/public envelope、真实ACL/ADS/handle标记IN_MEMORY或runtime-pending，不冒OS。
- **覆盖PASS派生。** 41 COVERED_STATIC/4 CONTRACT_GAP/7 RUNTIME_ONLY_PENDING；A-KEY-010/011由SR直接正负例转静态；四gaps为H-MIG-006、H-CONS-001、E-LOCK-008、F-DUR-013，前三明确不可伪造production authority，第四实际恢复durability，可作为授权runtime closure条件审阅。cfc仍41P/45F/7B，不继承PASS；真实OS/Windows/独立conformance与new runtime SHA93仍待。

静态技术内容可继续供架构审阅；唯一新阻塞是ZIP archive provenance尚未闭合。修正交付记录后无需改合同语义；实际runtime/产品/真机API37继续冻结。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-a862c4c3.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-a862c4c3.json)。
