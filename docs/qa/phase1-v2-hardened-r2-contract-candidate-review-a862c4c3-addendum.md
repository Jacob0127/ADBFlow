# a862c4c3 ZIP provenance 修正独立复核

**最终意见：撤销仅 ZIP provenance 的 HOLD；a862c4c3638819d151955b5602e58e1e7e220066 unsigned 静态技术内容及修正交付证据可接受供架构 v2.2 sign/freeze。** 仍非权威、产品 PASS、runtime/Windows/OS 通过；4 CONTRACT_GAP/7 RUNTIME_ONLY不变，后续须QA审新freeze、授权new runtime SHA真实Windows/fake-root93并关闭资源和runtime obligations。原a862报告保留不改，本addendum仅关闭ZIP证据边界。

实际核对：合同branch HEAD仍a862/tree7e05fc46…/父0150/N，候选worktree clean，无新commit。交付目录实际ZIP已由旧666548/75522185替换为664383/e31dd7d318f3435b80dff3d6af68521afa1f92b7692dd2aedc39ed95f3f14c06；prefixed tar256604f1…df3b与raw tarc02a4b42…9939保持。delivery-evidence/report/archive-verification/member manifest/correction report已更新；correction report明确旧ZIP为自定义Python ZIP已撤下，不是合同变新。

QA独立两次从exact a862/prefix adbflow-v2.2-r2-a862c4c36388/执行git -c core.autocrlf=false archive --format=zip：上轮QA自有ZIP与新目标artifacts/a862-zip-recheck/recheck.zip均为664383/e31dd7d318f3435b80dff3d6af68521afa1f92b7692dd2aedc39ed95f3f14c06，与交付字节/hash一致。Python zipfile独立读交付ZIP：83 entries、73 regular+10 dirs、prefix全匹配、CRC test null(PASS)、duplicates0、encrypted0；交付证据记录symlink/unsafe0、payload与prefixed TAR/Git blobs diff0。旧错误hash不再属于交付ZIP。

上轮QA已在同一ZIP字节e31d…上完成精确TAR解包及工具运行；本轮核对交付ZIP与上轮QA Git生成ZIP hash完全相同，并核对合同Git commit/tree/projection/v1未变。实际隔离输出：projection102/589943/5459f4ed…a16b，renderer --check rc0两docs匹配，validator rc0新projection/14-46-230-142/v1 canonical LF/markdown reproducible，strict1269/1269 unique PASS；实际stdout SHA b67badf9…3702，337逐行prefix/932 run-level，REJECTED_BAD_ACCEPT/NO_EXCEPTION/UNEXPECTED/空过0。本轮没有再次重跑ZIP解包后完整1269（上轮已在相同hash内容/TAR精确提取验证），不冒称第二次执行。

SR-01–04、strict F1–F4、BC/CE/HCONS/HMIG/ELOCK/P0/P1和41 COVERED_STATIC/4 CONTRACT_GAP/7 RUNTIME_ONLY_PENDING结论保持。cfc41P/45F/7B不继承；真机/API37/产品/认证及新runtime SHA93仍冻结待授权。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-a862c4c3-addendum.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-a862c4c3-addendum.json)。
