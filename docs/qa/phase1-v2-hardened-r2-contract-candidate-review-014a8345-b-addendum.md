# 014a8345 QA 更正：先前整体接受受限，B-1/B-2/B-3 未闭合

**最终意见：HOLD_CORRECTIONS_REQUIRED。先前QA对014a8345的unsigned整体接受已被B-1/B-2/B-3声明与实际不一致限定，不再作为架构sign/freeze依据。** 原报告不改，本addendum/evidence取代最终门槛。R-1键集闭集、H-1/H-2/M-1/F1-R核心及归档/projection/strict1297/历史正项仍保留。

## B-1 Medium阻断：R-2 separate未由oracle强制

源码约3135–3138只查old_observed is None，随后直接作为old_observed_map；schema/contract却声明REQUIRED_SEPARATE_IMMUTABLE_ORIGINAL_RAW_MAP。架构直接反例：合法首ROLLBACK_PLAN_PERSISTED cut调用planned_transition(observed=obs,old_observed=obs,rollback=True)返回ROLLBACK_REQUIRED_AUTHORIZED_FACT_PRESERVING；ROLLBACK_NEW_PENDING_CLEAR_PENDING也接受同一对象别名。后续从ROLLBACK_NEW_PENDING_CLEARED起五cut因当前内容不同而拒，故不是后续态冒充old，只是前两cut未落实separate字面。old_observed=None拒、空映射拒、独立正确原态过、63旧态变体拒。

修法：若坚持separate，代码应拒old_observed is observed并加身份别名负例，同时说明内容等价deepcopy无法由单值oracle证来源；或收窄声明为显式必填、可信不可变CREATE_ARM原始快照完整pin映射，静态oracle只验调用方提供内容，真实来源由runtime不可变存储/可信读取承担，不能称纯Python证明不可伪造来源。

## B-2 Medium：safe repr并非任意对象不逃逸

exact validator34–39附近acceptance_result仅repr后catch Exception，漏BaseException；sha256(rendered.encode('utf-8'))在try之外。架构直接反例：__repr__抛KeyboardInterrupt时直接传播；repr返回孤立代理项时encode抛UnicodeEncodeError。应catch BaseException并以固定占位处理KeyboardInterrupt/SystemExit，encode/hash亦在try内用errors='backslashreplace'或等价安全hash；任意对象须返回固定REJECTED_BAD_VALUE:NON_BOOLEAN:64hex且self_test_row_passed=False，不传播异常。添加两类direct regression。

## B-3 Low–Medium：builtin异常类型仅按名字

validator47–51 negative_exception_observation用type(exc).__name__比较TypeError/ValueError/KeyError，而非精确类身份。架构直接probe：Fake=type('TypeError',(Exception,),{}); negative_exception_observation('TypeError',Fake('forged'))返回TypeError且PASS=True；ContractError子类也不应冒充exact ContractError。须用type(exc) is TypeError/ValueError/KeyError/ContractError精确比较，补同名Fake/subclass负例并重跑negative guards。

## 覆盖/边界

R-1键闭集已独立通过（392未知越界拒、28 bomb values、合法ABSENT及正walk），但B-1使R-2“separate immutable original来源已证”不可宣称；B-2/B-3使F1-low“任意对象安全repr/精确builtin”降格。41/4/7暂受声明不一致影响，修后重派生。归档/projection4ec581…/595648/v1/strict1297/85/十版历史正项不改。四gaps/七BLOCKED不关闭；真实Windows/fake-root/OS CSPRNG/强杀/掉电/new runtime SHA93及产品/真机/API37待授权runtime，cfc41P/45F/7B不继承。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-014a8345-b-addendum.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-014a8345-b-addendum.json)。
