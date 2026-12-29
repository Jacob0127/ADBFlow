# f87a2f5e full-HOLD rework unsigned candidate 独立复核

**最终意见：HOLD_CORRECTIONS_REQUIRED。** f87a2f5eb56988cfcc62b3e4d6c7c8a8bc34b2d0 将H-CONS公共authority/validator参数移除并向sealed composition/context迁移，方向正确；但“sealed”只是Python模块内私有对象标记加dataclass字段，调用方可以导入同一模块私有seal并自行构造exact类型对象。该保护不是不可伪造能力，H-CONS调用方自证边界仍未关闭。

本轮实际检查：QA起点1b195bd clean；f87 commit/tree d0397dbb7c25f985025858be21b91c87118018bf/父589c90e865d7da680cffc1b663372f99b41e2ff4/%G?=N；相对589c恰5允许文件（contract/schema/docs/validator），无runtime/tests/v1/历史。在本任务时间窗内未完成独立归档/hash/1167全跑/名称digest/BC全矩阵，均不能标PASS；以下blocker来自对精确f87 validator的实际载入与源码直接检查。

## P0：Python seal可由调用方取得并伪造

tools/validate_contract_v2.py:1254 ProductionTrustComposition、随后ProtectedAuthorizationContext为普通frozen dataclass，含 _seal: object。require_production_trust_composition:1283检查 type(composition) is ProductionTrustComposition 且 _seal is _PRODUCTION_TRUST_COMPOSITION_SEAL；require_protected_authorization_context同样检查模块私有 _PROTECTED_AUTHORIZATION_CONTEXT_SEAL。Python模块属性没有访问控制，QA实际载入精确f87 validator得到：hasattr(v,'_PRODUCTION_TRUST_COMPOSITION_SEAL') == True；hasattr(v,'_PROTECTED_AUTHORIZATION_CONTEXT_SEAL') == True；type(v._PRODUCTION_TRUST_COMPOSITION_SEAL) == object。

调用方可直接 v.ProductionTrustComposition(... _seal=v._PRODUCTION_TRUST_COMPOSITION_SEAL)，或用object.__new__/object.__setattr__绕过frozen；构造结果的type和seal检查均通过，再自填registry/id/digest/context axes。故sealed dataclass只防无意误用，不形成cryptographic capability、不可伪造构造证明或独立authority。公共签名简化并不能阻止调用者重新获得seal常量。

修法：不要让可调用oracle接收可由调用方构造的authority对象。公共/生产路径应从独立受保护composition模块内部工厂直接产生结果并立即消费，调用方只传不可控业务输入；或使用进程边界、真实OS handle/ACL capability、HMAC keyed attestation等调用方不能读取/伪造的授权。至少将seal移出可导入模块并不可作为公共工具属性暴露，但纯Python同进程无法提供真正seal；测试应实际尝试import私有seal、dataclass构造、object.__new__/setattr并全部无法取得有效授权。

## 其它状态与边界

本轮未独立复算projection ce1bf45e…/556648、tar eb29…/zip7f69…、1167名称集合/245+922、85 unittest、H-MIG/E-LOCK/P0-2/P0-3/P1矩阵及BC/CE/F回归；不把worker数字当QA实跑。即使这些正项通过，上述seal伪造仍是P0。cfc仍41P/45F/7B，无runtime PASS继承；真实Windows/fake-root/OS CSPRNG/强杀/掉电等须新runtime SHA93项，7 BLOCKED不计PASS。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-f87a2f5e.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-f87a2f5e.json)。
