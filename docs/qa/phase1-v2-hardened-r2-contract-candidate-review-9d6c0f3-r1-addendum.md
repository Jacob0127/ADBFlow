# 9d6c0f3 QA 更正：整体接受受限，R-1/R-2/F1-low 未闭合

**最终意见：HOLD_CORRECTIONS_REQUIRED。先前 QA 对9d6c0f3的unsigned整体接受已被R-1唯一阻断及R-2/F1-low残余限定，不再作为架构sign/freeze依据。** 原报告不改，本addendum/evidence取代其最终门槛意见。归档/投影/strict1287/历史、H-1/M-1/F1-R核心和H-2已规划五role闭包仍有效，但不能推出caller observed映射完整闭集。

## R-1 Medium，唯一阻断：observed未知ref静默忽略

源码确认：r2_role_pins/r2_role_state约2993–3012只闭合并比较journal.planned_*_outputs角色声明。处理caller observed时约3110–3116/3365–3377只按planned output_ref做get/matches，从未比较set(observed)是否等于planned refs，也没有拒unknown ref。

架构直接probe七个CREATE rollback cuts：ROLLBACK_PLAN_PERSISTED、ROLLBACK_NEW_PENDING_CLEAR_PENDING、ROLLBACK_NEW_PENDING_CLEARED、ROLLBACK_NEW_LOCATOR_CLEAR_PENDING、ROLLBACK_NEW_LOCATOR_CLEARED、ROLLBACK_FACTS_VERIFIED、ROLLED_BACK。保持正确planned observations，仅额外加入 observed['rogue/extra-residual-role.json']=b'residual'，七cut均仍返回合法结果。已规划五ref改形与presence错位仍被拒，但未规划residual被静默忽略；合同/schema未声明observer是planned refs闭投影，也未允许忽略未知ref。

修法：native rollback/planned oracle对observed ref set做闭集校验，任何不在journal planned role refs中的额外key/任意路径在transition前拒；合法absent由省略planned ref或显式None表达，不能被额外未知ref污染。加七cut extra-residual负例、零成功/零推进断言，保留合法walk/absent正例。修前H-2“exact complete role/output closure”只能限定为已规划ref子集，不能作为整体静态闭合；41/4/7须重派生。

## R-2 Low–Medium：首个CREATE rollback cut省略old观察回退

源码约3112：old_observed_map = observed if old_observed is None else old_observed。首个ROLLBACK_PLAN_PERSISTED省略old_observed时以当前observed回退接受（old pair absent），后续cut省略则拒，API默认语义不对称。应设original-state观察必填，或明确从immutable CREATE_ARM raw派生，不能依赖省略默认。补省略/None/正确old state三种probe。

## F1-low：诊断marker与异常匹配残余

当前exact matcher不把普通False/0/object记PASS，但恶意自定义类名ACCEPT_OK可使REJECTED_BAD_VALUE诊断字面含marker；恶意__repr__可使直接helper抛异常，ok外层虽捕获但helper不稳。r2 bad()约6414仍以expected substring匹配异常文本；合成TypeError('prefix expected diagnostic suffix')可被negative guard误计PASS；当前962负例未见利用但机制不严。建议固定type代号并安全repr；bad()校验异常类/前缀精确或只收ContractError；加直接helper/adversarial diagnostic及ok/PASS汇点回归。

正项保留：ZIP Git provenance与三归档hash、projection925cc117…2f48、v1、strict1287打印与355+932作用域、H-1 18字段跨revision绑定、M-1 exact roles、F1-R普通值严格失败、H-2已规划refs/presence/raw检查。R-1否定unknown ref完整closure。四runtime gaps/七RUNTIME_ONLY或BLOCKED不关闭；真实Windows/OS CSPRNG/强杀/掉电/new runtime SHA93及产品/真机/API37待授权runtime，cfc41P/45F/7B不继承。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-9d6c0f3-r1-addendum.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-9d6c0f3-r1-addendum.json)。
