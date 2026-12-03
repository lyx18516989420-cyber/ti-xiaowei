# -*- coding: utf-8 -*-
"""
种子数据脚本：补充扶梯相关故障报告、维修案例、工单和知识库文档
覆盖3个扶梯特有故障：梳齿板异物卡阻、梯级断裂、制动距离超标
"""

import sys
import os
from io import BytesIO
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.models.fault import FaultReport
from app.models.case import RepairCase
from app.models.inspection import InspectionTemplate, InspectionTemplateStep, InspectionOrder, InspectionOrderStep
from app.models.maintenance import MaintenanceRecord
from app.models.device import Device
from app.models.knowledge import KnowledgeFile, KnowledgeChunk
from app.services.knowledge_service import KnowledgeService

engine = create_engine(settings.database_url, pool_pre_ping=True)
Session = sessionmaker(bind=engine)


# ============================================================
# 新增故障报告（3条扶梯相关）
# ============================================================
NEW_FAULT_REPORTS = [
    {
        "report_no": "FR-2026-006",
        "device_id": 18,       # FT-003 3号自动扶梯
        "device_name": "3号自动扶梯",
        "device_model": "奥的斯510NCE",
        "fault_description": "扶梯下行运行时，3楼至2楼段梳齿板处发出异响，随后扶梯自动停机。检查发现梳齿板与梯级踏板啮合处卡有金属异物（螺母M10），导致梳齿板齿条断裂3根，梯级踏板局部变形。安全开关动作使扶梯停止。",
        "fault_code": "E72-梳齿板异物卡阻",
        "location": "下部梳齿板区域",
        "status": "closed",
        "submitted_by": 3,
    },
    {
        "report_no": "FR-2026-007",
        "device_id": 19,       # FT-004 4号自动扶梯
        "device_name": "4号自动扶梯",
        "device_model": "蒂森克虏伯Velino",
        "fault_description": "扶梯运行中乘客报告3号梯级表面出现裂纹，伴有轻微异响。停机检查发现3号梯级踏面有一条长约80mm的横向裂纹，梯级齿条有2处断裂。梯级使用年限超过5年，铝合金材质疲劳老化。",
        "fault_code": "E78-梯级断裂",
        "location": "3号梯级（上行侧）",
        "status": "resolved",
        "submitted_by": 4,
    },
    {
        "report_no": "FR-2026-008",
        "device_id": 16,       # FT-001 1号自动扶梯
        "device_name": "1号自动扶梯",
        "device_model": "奥的斯510NCE",
        "fault_description": "扶梯空载制动距离测试结果为1.8m（标准要求0.6-1.5m），超出上限。满载制动距离测试结果为2.5m（标准要求1.0-2.0m），严重超标。制动力明显不足，存在乘客滑倒风险。制动器闸瓦磨损严重。",
        "fault_code": "E85-制动距离超标",
        "location": "主机/制动器",
        "status": "processing",
        "submitted_by": 3,
    },
]

# ============================================================
# 新增维修案例（3条扶梯相关）
# ============================================================
NEW_REPAIR_CASES = [
    {
        "case_no": "RC-2026-006",
        "device_id": 18,
        "fault_report_id": 6,
        "title": "3号扶梯梳齿板异物卡阻——更换梳齿板及清理梯级踏板",
        "device_name": "3号自动扶梯",
        "device_type": "escalator",
        "fault_description": "扶梯下行运行时，下部梳齿板处发出异响后自动停机。检查发现M10螺母卡入梳齿板与梯级啮合处，导致梳齿板齿条断裂3根，相邻梯级踏板局部变形（凹陷约2mm）。梳齿板安全开关已正确动作触发停机。",
        "fault_reason": "1. 乘客遗落M10螺母在梯级上，螺母随梯级运动至梳齿板啮合处卡入；\n2. 梳齿板使用已超过3年，齿条强度因磨损有所下降（齿厚减少约0.5mm），抗冲击能力降低；\n3. 梳齿板与梯级啮合间隙偏大（实测3.5mm，标准要求2-3mm），使异物更容易卡入；\n4. 现场缺少入口处异物检测装置或警示标识。",
        "repair_process": "1. 停止扶梯运行，断开主电源，挂「检修中」警示牌；\n2. 拆卸下部梳齿板护罩，取出卡住的M10螺母；\n3. 检查梳齿板损坏情况：3根齿条断裂，无法修复，需整体更换；\n4. 拆卸旧梳齿板（M6螺栓×8），检查梯级踏板变形情况：凹陷约2mm，使用专用工具校正至平整；\n5. 清理梯级踏板啮合齿槽内的金属碎屑；\n6. 安装新梳齿板（型号：OTIS 510NCE专用，不锈钢材质），调整与梯级啮合间隙至2.5mm（标准2-3mm）；\n7. 检查梳齿板安全开关动作状态，手动触发测试开关灵敏度正常；\n8. 在扶梯入口处增设异物提醒标识（「请勿携带松散物品」）；\n9. 通电试运行30分钟，梳齿板与梯级啮合正常无异响；\n10. 恢复正常运行。",
        "repair_result": "梳齿板更换完成，啮合间隙调至2.5mm（达标）。安全开关动作正常。连续运行7天无异常。建议在所有扶梯入口增设异物检测传感器。",
        "tools_used": "内六角扳手套装(4-10mm)、梳齿板拆卸工具、梯级踏板校正专用工具、塞尺、游标卡尺、金属碎屑清理刷、安全警示标识贴",
        "safety_notes": "1. 拆卸梳齿板前必须断开主电源；\n2. 梯级踏板校正时注意不要过度施力，防止踏板二次开裂；\n3. 安装后必须测试安全开关动作灵敏度；\n4. 试运行时注意观察全行程梳齿板与梯级啮合状态。",
        "status": "approved",
        "submitted_by": 3,
        "reviewed_by": 1,
        "reviewed_at": datetime(2026, 7, 8, 15, 0),
        "review_comment": "故障分析到位，维修步骤规范，安全措施充分，审核通过。",
    },
    {
        "case_no": "RC-2026-007",
        "device_id": 19,
        "fault_report_id": 7,
        "title": "4号扶梯梯级断裂——更换梯级及检查梯级导轨",
        "device_name": "4号自动扶梯",
        "device_type": "escalator",
        "fault_description": "扶梯运行中3号梯级（上行侧）踏面出现长约80mm的横向裂纹，梯级齿条有2处断裂。乘客听到异响后按下急停按钮。停机检查确认梯级铝合金材质疲劳，踏面裂纹贯穿性扩展，齿条断裂导致梯级结构强度严重下降。",
        "fault_reason": "1. 梯级使用年限超过5年（建议更换周期4-5年），铝合金材质在高频循环载荷下产生疲劳裂纹；\n2. 梯级导轨在3号位置有轻微磨损凹陷（约0.3mm），导致梯级运行时产生额外冲击载荷，加速疲劳；\n3. 扶梯长期满载运行（日均客流量超过8000人次），梯级承受载荷较大；\n4. 上次维保中未对梯级进行无损探伤检测，未能及时发现初始裂纹。",
        "repair_process": "1. 停止扶梯运行，断开主电源，设置检修围栏；\n2. 将3号梯级手动盘车至检修窗口位置（便于拆卸的位置）；\n3. 拆卸梯级固定螺栓（梯级主轴M12螺栓×2，梯级链连接销×2）；\n4. 使用专用梯级拆卸工具将损坏梯级从梯级链上取下；\n5. 检查梯级导轨：发现3号位置导轨面有0.3mm凹陷磨损，使用导轨打磨工具修复至平整（表面粗糙度Ra≤3.2）；\n6. 安装新梯级（型号：ThyssenKrupp Velino专用梯级，铝合金一体压铸，含防滑齿条），紧固主轴螺栓至45N·m；\n7. 检查梯级与导轨配合间隙：侧面间隙1.5mm（标准1-2mm），达标；\n8. 对相邻2号和4号梯级进行目视和敲击检查，未发现异常；\n9. 手动盘车3圈，确认梯级运行轨迹正常无干涉；\n10. 通电试运行：空载30分钟 + 模拟负载（50kg沙袋）15分钟，运行平稳无异响；\n11. 恢复正常运行。",
        "repair_result": "3号梯级更换完成，导轨修复到位。空载和负载试运行均正常。建议对全部梯级进行无损探伤检测，使用超过4年的梯级应重点检查。",
        "tools_used": "梯级拆卸专用工具、扭矩扳手(10-100N·m)、内六角扳手套装、导轨打磨工具、塞尺、表面粗糙度对比块、敲击检测锤、50kg沙袋(负载测试)",
        "safety_notes": "1. 梯级拆卸时必须两人配合，防止梯级坠落伤人；\n2. 导轨打磨时注意防止金属碎屑进入梯级链条；\n3. 新梯级安装后必须检查所有连接件紧固扭矩；\n4. 试运行必须先空载后负载，逐步验证。",
        "status": "approved",
        "submitted_by": 4,
        "reviewed_by": 1,
        "reviewed_at": datetime(2026, 7, 10, 11, 30),
        "review_comment": "原因分析准确，维修过程规范，无损检测建议有价值，审核通过。",
    },
    {
        "case_no": "RC-2026-008",
        "device_id": 16,
        "fault_report_id": 8,
        "title": "1号扶梯制动距离超标——更换制动器闸瓦及调整制动力",
        "device_name": "1号自动扶梯",
        "device_type": "escalator",
        "fault_description": "扶梯制动距离测试：空载1.8m（标准0.6-1.5m），满载2.5m（标准1.0-2.0m），均超出标准上限。制动力明显不足。检查发现制动器闸瓦摩擦片磨损至2mm（标准要求≥4mm），制动弹簧张力下降，制动盘表面有油污。",
        "fault_reason": "1. 制动器闸瓦摩擦片严重磨损，剩余厚度仅2mm（标准要求≥4mm），摩擦面积减少约40%，导致制动力不足；\n2. 制动弹簧长期使用（超过6年）产生疲劳，弹簧力下降约15%（实测张力450N，标准550N）；\n3. 制动盘表面有润滑油污染（来自附近驱动轴轴承润滑脂泄漏），降低了摩擦系数；\n4. 上次制动距离测试为1年前，未达到每季度测试制动距离的要求。",
        "repair_process": "1. 停止扶梯运行，断开主电源，挂「检修中」警示牌；\n2. 拆卸制动器护罩，检查制动器组件状态；\n3. 测量闸瓦摩擦片厚度：2mm（不达标，标准≥4mm），决定更换；\n4. 拆卸旧闸瓦组件（M8螺栓×4），检查制动盘表面：发现油污，使用刹车清洁剂清洗3次；\n5. 检查制动弹簧：使用弹簧测力计测量，实测张力450N（标准550N），弹簧疲劳，决定更换；\n6. 安装新制动弹簧（型号：OTIS 510NCE制动器专用），测量张力560N（达标）；\n7. 安装新闸瓦组件（摩擦片型号：半金属基复合材料，厚度8mm），调整闸瓦与制动盘间隙至0.5mm（标准0.3-0.8mm）；\n8. 检查驱动轴轴承密封状态，更换泄漏的油封（型号：TC40×62×8）；\n9. 手动释放和施加制动3次，确认制动器动作灵活无卡阻；\n10. 通电试运行后进行制动距离测试：\n    - 空载测试：制动距离1.2m（标准0.6-1.5m）✓\n    - 满载测试（等效载荷600kg）：制动距离1.6m（标准1.0-2.0m）✓\n11. 连续进行3次制动测试，结果一致且稳定；\n12. 恢复正常运行。",
        "repair_result": "制动距离恢复至标准范围：空载1.2m，满载1.6m，全部达标。制动力恢复，制动器动作灵活。建议每季度进行制动距离测试。",
        "tools_used": "弹簧测力计(0-1000N)、刹车清洁剂、扭矩扳手(5-50N·m)、内六角扳手套装、塞尺、制动距离测量仪、油封拆卸工具、等效载荷测试砝码(600kg)",
        "safety_notes": "1. 制动器维修必须断开主电源和检修开关；\n2. 制动盘清洁后必须等待清洁剂完全挥发再安装闸瓦；\n3. 制动距离测试必须在空载验证通过后再进行满载测试；\n4. 满载测试时测试区域严禁站人。",
        "status": "pending",
        "submitted_by": 3,
        "reviewed_by": None,
        "reviewed_at": None,
        "review_comment": None,
    },
]

# ============================================================
# 新增点检工单（3条扶梯相关）
# ============================================================
NEW_INSPECTION_ORDERS = [
    {
        "order_no": "INS-2026-007",
        "device_id": 18,       # FT-003 3号自动扶梯
        "template_id": 11,     # 自动扶梯-季度维保
        "order_name": "3号扶梯3季度维保",
        "inspection_type": "quarterly",
        "status": "completed",
        "assigned_to": 3,
        "created_by": 1,
        "started_at": datetime(2026, 7, 8, 9, 0),
        "completed_at": datetime(2026, 7, 8, 14, 0),
        "remark": "梳齿板更换后首次季度维保，重点检查啮合状态",
    },
    {
        "order_no": "INS-2026-008",
        "device_id": 19,       # FT-004 4号自动扶梯
        "template_id": 11,     # 自动扶梯-季度维保
        "order_name": "4号扶梯3季度维保",
        "inspection_type": "quarterly",
        "status": "in_progress",
        "assigned_to": 4,
        "created_by": 1,
        "started_at": datetime(2026, 7, 12, 13, 0),
        "completed_at": None,
        "remark": "梯级更换后季度维保，重点检查全梯级状态",
    },
    {
        "order_no": "INS-2026-009",
        "device_id": 20,       # RX-001 1号自动人行道
        "template_id": 14,     # 自动人行道-半月维保
        "order_name": "1号自动人行道7月半月维保",
        "inspection_type": "monthly",
        "status": "pending",
        "assigned_to": 3,
        "created_by": 1,
        "started_at": None,
        "completed_at": None,
        "remark": "常规半月维保，检查踏板和扶手带状态",
    },
]


# ============================================================
# 新增知识库文档（3条扶梯故障案例）
# ============================================================
NEW_KNOWLEDGE_DOCS = [
    {
        "filename": "故障案例_自动扶梯梳齿板异物卡阻维修.txt",
        "document_type": "fault_case",
        "content": """故障案例：自动扶梯梳齿板异物卡阻导致停机

一、故障概述
设备名称：3号自动扶梯（奥的斯510NCE）
设备编号：FT-003
故障代码：E72-梳齿板异物卡阻
发生时间：2026年7月6日
报告编号：FR-2026-006
案例编号：RC-2026-006

二、故障现象
扶梯下行运行时，下部梳齿板处发出异响，随后扶梯自动停机。检查发现梳齿板与梯级踏板啮合处卡有金属异物（M10螺母），导致梳齿板齿条断裂3根，梯级踏板局部变形（凹陷约2mm）。梳齿板安全开关正确动作触发停机，未造成人员伤害。

三、故障原因分析
1. 乘客遗落M10螺母在梯级上，螺母随梯级运动至梳齿板啮合处卡入。
2. 梳齿板使用已超过3年，齿条强度因磨损有所下降（齿厚减少约0.5mm），抗冲击能力降低。
3. 梳齿板与梯级啮合间隙偏大（实测3.5mm，标准要求2-3mm），使异物更容易卡入。
4. 现场缺少入口处异物检测装置或警示标识。

四、维修过程
1. 停止扶梯运行，断开主电源，挂「检修中」警示牌。
2. 拆卸下部梳齿板护罩，取出卡住的M10螺母。
3. 检查梳齿板损坏情况：3根齿条断裂，无法修复，需整体更换。
4. 拆卸旧梳齿板（M6螺栓×8），检查梯级踏板变形情况：凹陷约2mm，使用专用工具校正至平整。
5. 清理梯级踏板啮合齿槽内的金属碎屑。
6. 安装新梳齿板（型号：OTIS 510NCE专用，不锈钢材质），调整与梯级啮合间隙至2.5mm（标准2-3mm）。
7. 检查梳齿板安全开关动作状态，手动触发测试开关灵敏度正常。
8. 在扶梯入口处增设异物提醒标识。
9. 通电试运行30分钟，梳齿板与梯级啮合正常无异响。
10. 恢复正常运行。

五、维修结果
梳齿板更换完成，啮合间隙调至2.5mm（达标）。安全开关动作正常。连续运行7天无异常。

六、使用工具
内六角扳手套装(4-10mm)、梳齿板拆卸工具、梯级踏板校正专用工具、塞尺、游标卡尺、金属碎屑清理刷、安全警示标识贴。

七、安全注意事项
1. 拆卸梳齿板前必须断开主电源。
2. 梯级踏板校正时注意不要过度施力，防止踏板二次开裂。
3. 安装后必须测试安全开关动作灵敏度。
4. 试运行时注意观察全行程梳齿板与梯级啮合状态。

八、预防措施
1. 每半月维保中检查梳齿板与梯级啮合间隙，确保在2-3mm范围内。
2. 每月检查梳齿板齿条磨损状态，齿厚减少超过1mm时更换。
3. 在扶梯入口处设置异物提醒标识，建议安装异物检测传感器。
4. 梳齿板使用超过3年应评估更换，不锈钢材质寿命约5年。
5. 维保中检查安全开关触发灵敏度，确保异物卡入时能及时停机。
"""
    },
    {
        "filename": "故障案例_自动扶梯梯级断裂更换.txt",
        "document_type": "fault_case",
        "content": """故障案例：自动扶梯梯级踏面裂纹导致断裂

一、故障概述
设备名称：4号自动扶梯（蒂森克虏伯Velino）
设备编号：FT-004
故障代码：E78-梯级断裂
发生时间：2026年7月9日
报告编号：FR-2026-007
案例编号：RC-2026-007

二、故障现象
扶梯运行中乘客报告3号梯级（上行侧）踏面出现裂纹，伴有轻微异响。乘客按下急停按钮。停机检查发现3号梯级踏面有一条长约80mm的横向裂纹，梯级齿条有2处断裂。梯级铝合金材质疲劳老化，裂纹已贯穿性扩展，结构强度严重下降。

三、故障原因分析
1. 梯级使用年限超过5年（建议更换周期4-5年），铝合金材质在高频循环载荷下产生疲劳裂纹。
2. 梯级导轨在3号位置有轻微磨损凹陷（约0.3mm），导致梯级运行时产生额外冲击载荷，加速疲劳。
3. 扶梯长期满载运行（日均客流量超过8000人次），梯级承受载荷较大。
4. 上次维保中未对梯级进行无损探伤检测，未能及时发现初始裂纹。

四、维修过程
1. 停止扶梯运行，断开主电源，设置检修围栏。
2. 将3号梯级手动盘车至检修窗口位置。
3. 拆卸梯级固定螺栓（梯级主轴M12螺栓×2，梯级链连接销×2）。
4. 使用专用梯级拆卸工具将损坏梯级从梯级链上取下。
5. 检查梯级导轨：发现3号位置导轨面有0.3mm凹陷磨损，使用导轨打磨工具修复至平整（表面粗糙度Ra≤3.2）。
6. 安装新梯级（型号：ThyssenKrupp Velino专用梯级，铝合金一体压铸，含防滑齿条），紧固主轴螺栓至45N·m。
7. 检查梯级与导轨配合间隙：侧面间隙1.5mm（标准1-2mm），达标。
8. 对相邻2号和4号梯级进行目视和敲击检查，未发现异常。
9. 手动盘车3圈，确认梯级运行轨迹正常无干涉。
10. 通电试运行：空载30分钟 + 模拟负载（50kg沙袋）15分钟，运行平稳无异响。
11. 恢复正常运行。

五、维修结果
3号梯级更换完成，导轨修复到位。空载和负载试运行均正常。

六、使用工具
梯级拆卸专用工具、扭矩扳手(10-100N·m)、内六角扳手套装、导轨打磨工具、塞尺、表面粗糙度对比块、敲击检测锤、50kg沙袋(负载测试)。

七、安全注意事项
1. 梯级拆卸时必须两人配合，防止梯级坠落伤人。
2. 导轨打磨时注意防止金属碎屑进入梯级链条。
3. 新梯级安装后必须检查所有连接件紧固扭矩。
4. 试运行必须先空载后负载，逐步验证。

八、预防措施
1. 每季度对梯级进行目视检查，重点检查踏面和齿条有无裂纹。
2. 使用超过4年的梯级应进行无损探伤检测（渗透检测或超声波检测）。
3. 每半年检查梯级导轨磨损状态，发现凹陷超过0.2mm时修复。
4. 高客流扶梯（日均超过5000人次）梯级更换周期缩短至4年。
5. 建立梯级使用档案，记录每块梯级的安装时间和检测记录。
"""
    },
    {
        "filename": "故障案例_自动扶梯制动距离超标调整.txt",
        "document_type": "fault_case",
        "content": """故障案例：自动扶梯制动距离超标导致安全风险

一、故障概述
设备名称：1号自动扶梯（奥的斯510NCE）
设备编号：FT-001
故障代码：E85-制动距离超标
发生时间：2026年7月11日
报告编号：FR-2026-008
案例编号：RC-2026-008

二、故障现象
扶梯空载制动距离测试结果为1.8m（GB 16899标准要求0.6-1.5m），超出上限。满载制动距离测试结果为2.5m（标准要求1.0-2.0m），严重超标。制动力明显不足，存在乘客滑倒风险。制动器闸瓦摩擦片磨损严重，制动盘表面有油污。

三、故障原因分析
1. 制动器闸瓦摩擦片严重磨损，剩余厚度仅2mm（标准要求大于等于4mm），摩擦面积减少约40%，导致制动力不足。
2. 制动弹簧长期使用（超过6年）产生疲劳，弹簧力下降约15%（实测张力450N，标准550N）。
3. 制动盘表面有润滑油污染（来自附近驱动轴轴承润滑脂泄漏），降低了摩擦系数。
4. 上次制动距离测试为1年前，未达到每季度测试制动距离的要求。

四、维修过程
1. 停止扶梯运行，断开主电源，挂「检修中」警示牌。
2. 拆卸制动器护罩，检查制动器组件状态。
3. 测量闸瓦摩擦片厚度：2mm（不达标，标准≥4mm），决定更换。
4. 拆卸旧闸瓦组件（M8螺栓×4），检查制动盘表面：发现油污，使用刹车清洁剂清洗3次。
5. 检查制动弹簧：使用弹簧测力计测量，实测张力450N（标准550N），弹簧疲劳，决定更换。
6. 安装新制动弹簧（型号：OTIS 510NCE制动器专用），测量张力560N（达标）。
7. 安装新闸瓦组件（摩擦片型号：半金属基复合材料，厚度8mm），调整闸瓦与制动盘间隙至0.5mm（标准0.3-0.8mm）。
8. 检查驱动轴轴承密封状态，更换泄漏的油封（型号：TC40×62×8）。
9. 手动释放和施加制动3次，确认制动器动作灵活无卡阻。
10. 通电试运行后进行制动距离测试：
    - 空载测试：制动距离1.2m（标准0.6-1.5m）达标
    - 满载测试（等效载荷600kg）：制动距离1.6m（标准1.0-2.0m）达标
11. 连续进行3次制动测试，结果一致且稳定。
12. 恢复正常运行。

五、维修结果
制动距离恢复至标准范围：空载1.2m，满载1.6m，全部达标。制动力恢复，制动器动作灵活。

六、使用工具
弹簧测力计(0-1000N)、刹车清洁剂、扭矩扳手(5-50N·m)、内六角扳手套装、塞尺、制动距离测量仪、油封拆卸工具、等效载荷测试砝码(600kg)。

七、安全注意事项
1. 制动器维修必须断开主电源和检修开关。
2. 制动盘清洁后必须等待清洁剂完全挥发再安装闸瓦。
3. 制动距离测试必须在空载验证通过后再进行满载测试。
4. 满载测试时测试区域严禁站人。

八、预防措施
1. 每季度进行制动距离测试，空载和满载均需测试。
2. 每月检查闸瓦摩擦片厚度，低于4mm时更换。
3. 每季度检查制动弹簧张力，低于标准值10%时更换。
4. 每月检查制动盘表面清洁状态，发现油污立即清洁并排查泄漏源。
5. 制动器使用超过6年应整体评估，关键部件（弹簧、闸瓦）建议预防性更换。
6. 建立制动距离测试趋势档案，发现制动距离增大趋势时提前维护。
"""
    },
]


class MockUploadFile:
    def __init__(self, filename: str, content: str):
        self.filename = filename
        self.file = BytesIO(content.encode("utf-8"))


def seed_new_fault_reports(session):
    existing = session.query(FaultReport).filter(
        FaultReport.report_no.in_([r["report_no"] for r in NEW_FAULT_REPORTS])
    ).count()
    if existing > 0:
        print(f"  新故障报告已存在 {existing} 条，跳过")
        return
    for data in NEW_FAULT_REPORTS:
        session.add(FaultReport(**data))
    session.commit()
    print(f"  ✅ 创建 {len(NEW_FAULT_REPORTS)} 条扶梯故障报告")


def seed_new_repair_cases(session):
    existing = session.query(RepairCase).filter(
        RepairCase.case_no.in_([c["case_no"] for c in NEW_REPAIR_CASES])
    ).count()
    if existing > 0:
        print(f"  新维修案例已存在 {existing} 条，跳过")
        return
    for data in NEW_REPAIR_CASES:
        session.add(RepairCase(**data))
    session.commit()
    print(f"  ✅ 创建 {len(NEW_REPAIR_CASES)} 条扶梯维修案例")


def seed_new_inspection_orders(session):
    existing = session.query(InspectionOrder).filter(
        InspectionOrder.order_no.in_([o["order_no"] for o in NEW_INSPECTION_ORDERS])
    ).count()
    if existing > 0:
        print(f"  新工单已存在 {existing} 条，跳过")
        return
    for order_data in NEW_INSPECTION_ORDERS:
        order = InspectionOrder(**order_data)
        session.add(order)
        session.flush()

        template_steps = session.query(InspectionTemplateStep).filter(
            InspectionTemplateStep.template_id == order_data["template_id"]
        ).order_by(InspectionTemplateStep.step_order).all()

        completed = order_data["status"] == "completed"
        in_progress = order_data["status"] == "in_progress"

        for idx, ts in enumerate(template_steps):
            step = InspectionOrderStep(
                order_id=order.id,
                template_step_id=ts.id,
                step_order=ts.step_order,
                area=ts.area,
                item_name=ts.item_name,
                item_content=ts.item_content or "",
                standard=ts.standard,
            )
            if completed:
                step.result = "normal"
                step.checked_by = order_data["assigned_to"]
                step.checked_at = order_data["completed_at"]
                step.remark = "检查正常"
            elif in_progress:
                if idx < len(template_steps) // 2:
                    step.result = "normal"
                    step.checked_by = order_data["assigned_to"]
                    step.checked_at = datetime.now()
                    step.remark = "检查正常"
                else:
                    step.result = "unchecked"
            session.add(step)
    session.commit()
    print(f"  ✅ 创建 {len(NEW_INSPECTION_ORDERS)} 条扶梯点检工单（含步骤）")


def seed_new_maintenance_records(session):
    completed_orders = session.query(InspectionOrder).filter(
        InspectionOrder.status == "completed",
        InspectionOrder.order_no.in_([o["order_no"] for o in NEW_INSPECTION_ORDERS])
    ).all()

    new_count = 0
    for order in completed_orders:
        existing_mr = session.query(MaintenanceRecord).filter(
            MaintenanceRecord.order_id == order.id
        ).count()
        if existing_mr > 0:
            continue

        steps = session.query(InspectionOrderStep).filter(
            InspectionOrderStep.order_id == order.id
        ).all()
        total = len(steps)
        normal = sum(1 for s in steps if s.result == "normal")
        abnormal = sum(1 for s in steps if s.result == "abnormal")

        device = session.query(Device).filter(Device.id == order.device_id).first()
        conclusion = "维保检查全部正常，设备运行状态良好"

        record = MaintenanceRecord(
            record_no=order.order_no.replace("INS-", "MR-"),
            order_id=order.id,
            device_id=order.device_id,
            device_name=device.device_name if device else "",
            device_code=device.device_code if device else "",
            device_type=device.device_type if device else "",
            maintenance_company="迅达电梯维保有限公司",
            responsible_person="张工",
            inspection_type=order.inspection_type,
            order_no=order.order_no,
            start_time=order.started_at,
            end_time=order.completed_at,
            total_items=total,
            normal_items=normal,
            abnormal_items=abnormal,
            not_applicable_items=0,
            conclusion=conclusion,
            report_content=f"维保报告\n\n设备：{device.device_name if device else ''}\n工单：{order.order_no}\n类型：{order.inspection_type}\n检查项：{total}\n正常：{normal}\n异常：{abnormal}\n结论：{conclusion}\n备注：{order.remark or ''}",
            audit_status="approved",
            generated_by=order.assigned_to or 1,
        )
        session.add(record)
        new_count += 1
    session.commit()
    print(f"  ✅ 创建 {new_count} 条维保记录")


def seed_new_knowledge_docs(session):
    existing = session.query(KnowledgeFile).filter(
        KnowledgeFile.original_filename.in_([d["filename"] for d in NEW_KNOWLEDGE_DOCS])
    ).count()
    if existing > 0:
        print(f"  新知识库文档已存在 {existing} 条，跳过")
        return
    for i, doc in enumerate(NEW_KNOWLEDGE_DOCS, 1):
        upload_file = MockUploadFile(filename=doc["filename"], content=doc["content"])
        kf, chunks = KnowledgeService.create_file_and_chunks(
            db=session, file=upload_file,
            document_type=doc["document_type"], uploaded_by=1
        )
        print(f"  ✅ {doc['filename']} -> ID={kf.id}, 分块={chunks}")


def main():
    print("=" * 60)
    print("开始导入扶梯相关补充数据...")
    print("=" * 60)

    session = Session()
    try:
        print("\n[1/5] 故障报告")
        seed_new_fault_reports(session)

        print("\n[2/5] 维修案例")
        seed_new_repair_cases(session)

        print("\n[3/5] 点检工单")
        seed_new_inspection_orders(session)

        print("\n[4/5] 维保记录")
        seed_new_maintenance_records(session)

        print("\n[5/5] 知识库文档")
        seed_new_knowledge_docs(session)

        print("\n" + "=" * 60)
        print("✅ 扶梯补充数据导入完成！")

        # 统计
        fr_total = session.query(FaultReport).count()
        rc_total = session.query(RepairCase).count()
        io_total = session.query(InspectionOrder).filter(InspectionOrder.order_no.like("INS-2026-%")).count()
        kf_total = session.query(KnowledgeFile).count()
        kc_total = session.query(KnowledgeChunk).count()

        fr_esc = session.query(FaultReport).filter(FaultReport.device_name.like("%扶梯%")).count()
        rc_esc = session.query(RepairCase).filter(RepairCase.title.like("%扶梯%")).count()
        io_esc = session.query(InspectionOrder).filter(InspectionOrder.order_name.like("%扶梯%"), InspectionOrder.order_no.like("INS-2026-%")).count()
        kf_esc = session.query(KnowledgeFile).filter(KnowledgeFile.original_filename.like("%扶梯%")).count()

        print(f"\n  故障报告: {fr_total} 条 (扶梯: {fr_esc})")
        print(f"  维修案例: {rc_total} 条 (扶梯: {rc_esc})")
        print(f"  点检工单: {io_total} 条 (扶梯: {io_esc})")
        print(f"  知识库:   {kf_total} 文件, {kc_total} 分块 (扶梯: {kf_esc})")
        print("=" * 60)
    except Exception as e:
        session.rollback()
        print(f"\n❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        session.close()


if __name__ == "__main__":
    main()
