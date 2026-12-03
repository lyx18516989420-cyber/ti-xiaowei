# -*- coding: utf-8 -*-
"""
种子数据脚本：故障报告 + 维修案例 + 点检工单 + 维保记录
基于真实电梯维保场景，依据 TSG T5001-2017《电梯维护保养规则》
"""

import sys
import os
import random
from datetime import datetime, timedelta

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.models.device import Device
from app.models.user import User
from app.models.fault import FaultReport
from app.models.case import RepairCase
from app.models.inspection import InspectionTemplate, InspectionTemplateStep, InspectionOrder, InspectionOrderStep
from app.models.maintenance import MaintenanceRecord
from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
Session = sessionmaker(bind=engine)


# ============================================================
# 故障报告数据（5条）
# ============================================================
FAULT_REPORTS = [
    {
        "report_no": "FR-2026-001",
        "device_id": 3,        # DT-001 1号客梯
        "device_name": "1号客梯",
        "device_model": "三菱LEHYN-III",
        "fault_description": "电梯运行至5楼时出现异常震动，伴随金属摩擦声，轿厢有明显抖动感，乘客恐慌按下报警按钮。",
        "fault_code": "E42-导靴异常",
        "location": "井道/导轨/5楼楼层段",
        "status": "closed",
        "submitted_by": 3,     # worker1
    },
    {
        "report_no": "FR-2026-002",
        "device_id": 7,        # DT-005 5号客梯
        "device_name": "5号客梯",
        "device_model": "日立UAX",
        "fault_description": "电梯门无法正常关闭，反复开关门3次后停在开门状态，层门光幕疑似失效，无法响应遮挡信号。",
        "fault_code": "E18-门光幕故障",
        "location": "1楼层门/光幕传感器",
        "status": "resolved",
        "submitted_by": 4,     # worker2
    },
    {
        "report_no": "FR-2026-003",
        "device_id": 16,       # FT-001 1号自动扶梯
        "device_name": "1号自动扶梯",
        "device_model": "奥的斯510NCE",
        "fault_description": "扶梯运行中右侧扶手带速度与梯级不同步，偏差超过5%，扶手带表面有局部磨损裂纹，乘客反映扶手带打滑。",
        "fault_code": "E55-扶手带打滑",
        "location": "右侧扶手带驱动段",
        "status": "processing",
        "submitted_by": 3,
    },
    {
        "report_no": "FR-2026-004",
        "device_id": 10,       # DT-008 8号客梯
        "device_name": "8号客梯",
        "device_model": "通力MonoSpace500",
        "fault_description": "电梯平层精度超标，轿厢地坎高于层站地坎约35mm，乘客进出有绊倒风险。下行平层尤为明显。",
        "fault_code": "E31-平层超差",
        "location": "井道/平层感应器",
        "status": "advised",
        "submitted_by": 5,     # worker
    },
    {
        "report_no": "FR-2026-005",
        "device_id": 17,       # FT-002 2号自动扶梯
        "device_name": "2号自动扶梯",
        "device_model": "蒂森克虏伯Velino",
        "fault_description": "扶梯主驱动链润滑不足，运行时链条有干摩擦异响，链轮齿面可见轻微磨损。需紧急补充润滑脂并检查张紧度。",
        "fault_code": "E67-驱动链润滑不足",
        "location": "主机/驱动链条",
        "status": "pending",
        "submitted_by": 4,
    },
]

# ============================================================
# 维修案例数据（5条，对应5个故障报告）
# ============================================================
REPAIR_CASES = [
    {
        "case_no": "RC-2026-001",
        "device_id": 3,
        "fault_report_id": 1,
        "title": "1号客梯导靴磨损导致运行异响——更换滑动导靴及导轨润滑",
        "device_name": "1号客梯",
        "device_type": "traction_elevator",
        "fault_description": "电梯运行至5楼时出现异常震动，伴随金属摩擦声，轿厢有明显抖动感。经现场检查发现5楼楼层段导轨润滑不良，轿厢滑动导靴靴衬严重磨损（磨损量达3.2mm），导致导靴与导轨间隙过大，运行时产生晃动和金属摩擦声。",
        "fault_reason": "1. 导轨日常润滑维护不到位，润滑油干涸；2. 滑动导靴靴衬已达磨损极限（标准≤2mm，实测3.2mm），未及时更换；3. 导轨表面在5楼楼层段有轻微锈蚀，加剧了靴衬磨损。",
        "repair_process": "1. 设置检修运行模式，将轿厢停至5楼层站位置；\n2. 断开主电源，挂「有人工作，禁止合闸」警示牌；\n3. 在轿顶检查导轨润滑状态，确认润滑油干涸；\n4. 拆卸旧滑动导靴组件（M8螺栓×4），取出磨损靴衬；\n5. 清洁导轨表面，使用320目砂纸打磨锈蚀部位，擦拭干净后涂抹导轨油（VG220）；\n6. 安装新靴衬（尼龙+二硫化钼材质），调整导靴与导轨间隙至0.5mm；\n7. 对全程导轨补充润滑；\n8. 恢复电源，检修运行全程测试，异响消除、震动恢复正常；\n9. 清理现场，恢复电梯正常运行。",
        "repair_result": "故障彻底排除。检修运行测试全程无异响无异常震动，轿厢水平方向震动加速度≤15cm/s²（符合GB/T 24474要求）。建议后续半月维保中加强导轨润滑检查。",
        "tools_used": "320目砂纸、导轨油VG220、扳手套件(10-19mm)、塞尺、震动加速度检测仪、靴衬拆卸工具",
        "safety_notes": "1. 检修前必须断开主电源并挂牌；\n2. 轿顶作业需佩戴安全帽和安全带；\n3. 检修运行前确认井道内无其他人员；\n4. 导轨油为易燃品，远离火源。",
        "status": "approved",
        "submitted_by": 3,
        "reviewed_by": 1,
        "reviewed_at": datetime(2026, 6, 20, 14, 30),
        "review_comment": "案例描述详实，原因分析到位，维修步骤规范，审核通过。",
    },
    {
        "case_no": "RC-2026-002",
        "device_id": 7,
        "fault_report_id": 2,
        "title": "5号客梯层门光幕失效——更换光幕传感器及调整安装位置",
        "device_name": "5号客梯",
        "device_type": "traction_elevator",
        "fault_description": "电梯1楼层门无法正常关闭，反复开关门3次后停在开门状态。经检查光幕发射器红灯常亮，接收器无信号响应，遮挡光幕时门不反转，确认为光幕系统失效。",
        "fault_reason": "1. 光幕发射器红外线发射管老化，发射功率衰减至正常值的30%以下；2. 光幕安装支架因长期门运动震动产生松动，发射器与接收器对中性偏差超过5mm；3. 光幕表面附着灰尘，进一步减弱了信号强度。",
        "repair_process": "1. 将电梯开至1层，设为检修模式；\n2. 断开层门光幕电源（DC24V）；\n3. 拆卸旧光幕发射器及接收器组件，检查安装支架发现螺栓松动；\n4. 紧固支架螺栓，校正发射器与接收器对中性（偏差≤1mm）；\n5. 安装新光幕组件（品牌：SVEA SL-CXT，红外线126束），接线确认极性；\n6. 通电测试，遮挡测试：使用标准测试杆（Φ30mm）在门区不同高度遮挡，门均能正常反转；\n7. 连续开关门20次，无异常；\n8. 清洁光幕表面，加装防尘罩；\n9. 恢复正常运行。",
        "repair_result": "光幕功能完全恢复，遮挡响应时间<0.5秒（符合GB/T 7588要求）。连续运行30天无复发。建议定期清洁光幕表面，每月检查支架紧固状态。",
        "tools_used": "十字螺丝刀、万用表、光幕测试杆(Φ30mm)、内六角扳手套装、水平尺",
        "safety_notes": "1. 更换光幕前务必断开DC24V电源；\n2. 层门作业需设置安全护栏，防止人员坠落井道；\n3. 光幕接线注意极性，反接可能损坏器件。",
        "status": "approved",
        "submitted_by": 4,
        "reviewed_by": 1,
        "reviewed_at": datetime(2026, 6, 25, 10, 15),
        "review_comment": "维修过程规范，测试方法正确，审核通过。",
    },
    {
        "case_no": "RC-2026-003",
        "device_id": 16,
        "fault_report_id": 3,
        "title": "1号扶梯扶手带打滑——调整张紧度并更换磨损扶手带",
        "device_name": "1号自动扶梯",
        "device_type": "escalator",
        "fault_description": "扶梯运行中右侧扶手带速度与梯级速度偏差达8%（标准≤2%），扶手带表面有局部磨损裂纹，乘客反映握持时打滑。使用测速仪检测：梯速0.5m/s，扶手带速度0.46m/s。",
        "fault_reason": "1. 扶手带张紧轮弹簧疲劳，张紧力不足（实测150N，标准250-300N）；2. 扶手带使用已超过3年，表面橡胶磨损老化，摩擦系数降低；3. 扶手带驱动轮表面有油污残留，降低了摩擦力。",
        "repair_process": "1. 停止扶梯运行，断开主电源，挂「检修中」警示牌；\n2. 拆卸扶手带端部护罩，检查张紧轮组件；\n3. 使用张力计测量扶手带张紧力：150N（不达标）；\n4. 调整张紧轮弹簧至280N，复测速度偏差降至4%（仍不达标）；\n5. 检查扶手带表面发现深度磨损裂纹（长50mm，深3mm），决定更换扶手带；\n6. 拆卸旧扶手带，清洁驱动轮表面油污（使用异丙醇擦拭）；\n7. 安装新扶手带（型号：OTIS 510NCE专用，周长9850mm），调整张紧力至280N；\n8. 手动盘车2圈，确认扶手带运行轨迹正常无跑偏；\n9. 通电试运行30分钟，测速仪检测：梯速0.5m/s，扶手带速度0.495m/s，偏差1%（达标）；\n10. 恢复正常运行。",
        "repair_result": "扶手带速度偏差降至1%，符合GB 16899标准（≤2%）。运行平稳无异响。建议每季度检查张紧力，扶手带达到2mm磨损深度时及时更换。",
        "tools_used": "扶手带张力计、测速仪、异丙醇清洁剂、内六角扳手套装(5-12mm)、扶手带拆卸专用工具、盘车手柄",
        "safety_notes": "1. 扶梯检修必须断开主电源和检修开关；\n2. 扶手带安装时注意方向标识，反向安装会导致异常磨损；\n3. 试运行前确保所有护罩已安装到位。",
        "status": "approved",
        "submitted_by": 3,
        "reviewed_by": 1,
        "reviewed_at": datetime(2026, 7, 2, 16, 0),
        "review_comment": "故障原因分析准确，维修步骤详细，数据支撑充分，审核通过。",
    },
    {
        "case_no": "RC-2026-004",
        "device_id": 10,
        "fault_report_id": 4,
        "title": "8号客梯平层超差——调整平层感应器及更换遮磁板",
        "device_name": "8号客梯",
        "device_type": "traction_elevator",
        "fault_description": "电梯下行至各楼层时轿厢地坎持续高于层站地坎约30-35mm（标准±10mm），上行平层基本正常。乘客进出有绊倒风险，已有2起差点摔倒报告。",
        "fault_reason": "1. 下行平层感应器（型号：Kone LMS-2）磁感应灵敏度下降，因长期使用内部干簧管老化；2. 井道内遮磁板安装位置偏移约5mm（下行方向），导致感应信号时机延迟；3. 检修记录显示上次平层调整为2年前，超过建议调整周期。",
        "repair_process": "1. 将电梯设为检修模式，逐层检查平层精度数据；\n2. 在各楼层使用平层测量仪记录数据：上行偏差+3~5mm（正常），下行偏差+30~35mm（超差）；\n3. 检查下行平层感应器，发现遮磁板固定螺栓松动，板体下移约5mm；\n4. 拆卸旧平层感应器，万用表测试干簧管导通电阻不稳定（正常应<1Ω，实测3-8Ω波动）；\n5. 安装新平层感应器，调整安装位置使感应面与遮磁板间距为8mm（标准6-10mm）；\n6. 校正遮磁板位置，紧固螺栓至20N·m，使用螺纹紧固胶防松；\n7. 检修运行逐层校准：通过调整感应器安装支架微调，使各楼层下行平层偏差降至±5mm以内；\n8. 正常运行模式连续运行20次（每层上下各5次），复测平层精度全部达标；\n9. 恢复正常运行。",
        "repair_result": "各楼层下行平层偏差降至+2~5mm（标准±10mm），上行保持+3~5mm，全部达标。连续运行15天无复发。建议每年进行一次平层精度校准。",
        "tools_used": "平层测量仪、万用表、内六角扳手套装、扭矩扳手(5-50N·m)、螺纹紧固胶(Loctite 243)、感应器间距调整规",
        "safety_notes": "1. 平层校准需多次检修运行，注意井道安全；\n2. 遮磁板调整后必须使用螺纹紧固胶防松；\n3. 校准完成后需连续测试不少于10次确认稳定性。",
        "status": "pending",
        "submitted_by": 5,
        "reviewed_by": None,
        "reviewed_at": None,
        "review_comment": None,
    },
    {
        "case_no": "RC-2026-005",
        "device_id": 17,
        "fault_report_id": 5,
        "title": "2号扶梯驱动链润滑不足——补充润滑脂并调整张紧度",
        "device_name": "2号自动扶梯",
        "device_type": "escalator",
        "fault_description": "扶梯运行时主驱动链条有干摩擦异响，检查发现链条表面干燥无油膜，链轮齿面可见轻微磨损痕迹。使用油膜检测仪测量链条表面油膜厚度<5μm（标准≥20μm）。",
        "fault_reason": "1. 自动润滑系统油箱液位低于最低刻度线，润滑泵未及时吸油导致润滑中断；2. 润滑管路末端接头松动，润滑油泄漏；3. 链条张紧度偏大（实测下垂量8mm，标准15-20mm），加剧了链条与链轮的摩擦。",
        "repair_process": "1. 停止扶梯运行，断开主电源；\n2. 检查自动润滑系统：油箱液位低于最低刻度，润滑管路末端接头有油渍；\n3. 补充链条润滑脂（型号：Klüberfood NH1 CH 2-100，食品级），油箱加满至最高刻度；\n4. 紧固管路接头，手动触发润滑泵3次，确认管路无泄漏、出油正常；\n5. 检查链条张紧度：使用张紧度测量仪测量下垂量8mm（标准15-20mm，偏紧）；\n6. 调整张紧弹簧，使下垂量至17mm（标准范围内）；\n7. 手动盘车3圈，使润滑脂均匀分布到链节和链轮齿面；\n8. 通电试运行15分钟，异响消除；\n9. 油膜复测：链条表面油膜厚度28μm（达标）；\n10. 恢复正常运行。",
        "repair_result": "链条干摩擦异响消除，油膜厚度恢复至28μm（标准≥20μm），张紧度调至正常范围。建议每周检查润滑系统油箱液位，每月检查管路密封性。",
        "tools_used": "油膜检测仪、链条张紧度测量仪、手动盘车手柄、内六角扳手套装、润滑脂加注泵、清洁抹布",
        "safety_notes": "1. 使用食品级润滑脂，避免污染乘客接触面；\n2. 润滑后需手动盘车使油脂均匀分布，不可直接通电高速运行；\n3. 张紧度调整后需检查链轮对中情况。",
        "status": "pending",
        "submitted_by": 4,
        "reviewed_by": None,
        "reviewed_at": None,
        "review_comment": None,
    },
]

# ============================================================
# 点检工单数据（6条，不同状态覆盖）
# ============================================================
INSPECTION_ORDERS = [
    {
        "order_no": "INS-2026-001",
        "device_id": 3,        # DT-001 1号客梯
        "template_id": 3,      # 曳引电梯-半月维保
        "order_name": "1号客梯6月半月维保",
        "inspection_type": "monthly",
        "status": "completed",
        "assigned_to": 3,      # worker1
        "created_by": 1,       # admin
        "started_at": datetime(2026, 6, 15, 9, 0),
        "completed_at": datetime(2026, 6, 15, 11, 30),
        "remark": "半月维保按计划完成，导靴润滑已补充",
    },
    {
        "order_no": "INS-2026-002",
        "device_id": 7,        # DT-005 5号客梯
        "template_id": 4,      # 曳引电梯-季度维保
        "order_name": "5号客梯2季度维保",
        "inspection_type": "quarterly",
        "status": "completed",
        "assigned_to": 4,      # worker2
        "created_by": 1,
        "started_at": datetime(2026, 6, 28, 14, 0),
        "completed_at": datetime(2026, 6, 28, 17, 30),
        "remark": "季度维保完成，光幕系统已更换",
    },
    {
        "order_no": "INS-2026-003",
        "device_id": 16,       # FT-001 1号自动扶梯
        "template_id": 10,     # 自动扶梯-半月维保
        "order_name": "1号扶梯7月半月维保",
        "inspection_type": "monthly",
        "status": "in_progress",
        "assigned_to": 3,      # worker1
        "created_by": 1,
        "started_at": datetime(2026, 7, 10, 9, 30),
        "completed_at": None,
        "remark": "扶手带更换后首次维保，重点关注运行状态",
    },
    {
        "order_no": "INS-2026-004",
        "device_id": 10,       # DT-008 8号客梯
        "template_id": 3,      # 曳引电梯-半月维保
        "order_name": "8号客梯7月半月维保",
        "inspection_type": "monthly",
        "status": "in_progress",
        "assigned_to": 5,      # worker
        "created_by": 1,
        "started_at": datetime(2026, 7, 12, 10, 0),
        "completed_at": None,
        "remark": "平层调整后首次维保，重点检查平层精度",
    },
    {
        "order_no": "INS-2026-005",
        "device_id": 17,       # FT-002 2号自动扶梯
        "template_id": 10,     # 自动扶梯-半月维保
        "order_name": "2号扶梯7月半月维保",
        "inspection_type": "monthly",
        "status": "pending",
        "assigned_to": 4,      # worker2
        "created_by": 1,
        "started_at": None,
        "completed_at": None,
        "remark": "待驱动链润滑修复后执行",
    },
    {
        "order_no": "INS-2026-006",
        "device_id": 13,       # DT-011 11号货梯
        "template_id": 16,     # 载货电梯-半月维保
        "order_name": "11号货梯7月半月维保",
        "inspection_type": "monthly",
        "status": "pending",
        "assigned_to": 3,      # worker1
        "created_by": 1,
        "started_at": None,
        "completed_at": None,
        "remark": "常规半月维保",
    },
]


def seed_fault_reports(session):
    """创建故障报告"""
    existing = session.query(FaultReport).count()
    if existing > 0:
        print(f"  故障报告已存在 {existing} 条，跳过")
        return
    
    for data in FAULT_REPORTS:
        report = FaultReport(**data)
        session.add(report)
    session.commit()
    print(f"  ✅ 创建 {len(FAULT_REPORTS)} 条故障报告")


def seed_repair_cases(session):
    """创建维修案例"""
    existing = session.query(RepairCase).count()
    if existing > 0:
        print(f"  维修案例已存在 {existing} 条，跳过")
        return
    
    for data in REPAIR_CASES:
        case = RepairCase(**data)
        session.add(case)
    session.commit()
    print(f"  ✅ 创建 {len(REPAIR_CASES)} 条维修案例")


def seed_inspection_orders(session):
    """创建点检工单（含步骤）"""
    existing = session.query(InspectionOrder).filter(
        InspectionOrder.order_no.like("INS-2026-%")
    ).count()
    if existing > 0:
        print(f"  点检工单(INS-2026-*)已存在 {existing} 条，跳过")
        return
    
    for order_data in INSPECTION_ORDERS:
        # 创建工单
        order = InspectionOrder(**order_data)
        session.add(order)
        session.flush()  # 获取 order.id
        
        # 获取模板步骤，复制到工单步骤
        template_steps = session.query(InspectionTemplateStep).filter(
            InspectionTemplateStep.template_id == order_data["template_id"]
        ).order_by(InspectionTemplateStep.step_order).all()
        
        # 如果是已完成的工单，生成检查结果；进行中的工单部分有结果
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
                # 已完成工单：大部分正常，少量异常
                if idx == 0:
                    step.result = "normal"
                    step.checked_by = order_data["assigned_to"]
                    step.checked_at = order_data["completed_at"]
                    step.remark = "检查正常"
                elif idx == len(template_steps) - 1:
                    step.result = "normal"
                    step.checked_by = order_data["assigned_to"]
                    step.checked_at = order_data["completed_at"]
                    step.remark = "检查正常"
                else:
                    # 随机3个异常项
                    if idx in [5, 10, 15] and order_data["order_no"] == "INS-2026-001":
                        step.result = "abnormal"
                        step.checked_by = order_data["assigned_to"]
                        step.checked_at = order_data["completed_at"]
                        step.remark = "发现异常：需处理"
                    else:
                        step.result = "normal"
                        step.checked_by = order_data["assigned_to"]
                        step.checked_at = order_data["completed_at"]
                        step.remark = "检查正常"
            elif in_progress:
                # 进行中工单：前半部分已检查，后半部分未检查
                if idx < len(template_steps) // 2:
                    step.result = "normal"
                    step.checked_by = order_data["assigned_to"]
                    step.checked_at = datetime.now()
                    step.remark = "检查正常"
                else:
                    step.result = "unchecked"
            
            session.add(step)
    
    session.commit()
    print(f"  ✅ 创建 {len(INSPECTION_ORDERS)} 条点检工单（含步骤）")


def seed_maintenance_records(session):
    """为已完成的工单创建维保记录"""
    existing = session.query(MaintenanceRecord).count()
    if existing > 0:
        print(f"  维保记录已存在 {existing} 条，跳过")
        return
    
    completed_orders = session.query(InspectionOrder).filter(
        InspectionOrder.status == "completed",
        InspectionOrder.order_no.like("INS-2026-%")
    ).all()
    
    for order in completed_orders:
        steps = session.query(InspectionOrderStep).filter(
            InspectionOrderStep.order_id == order.id
        ).all()
        
        total = len(steps)
        normal = sum(1 for s in steps if s.result == "normal")
        abnormal = sum(1 for s in steps if s.result == "abnormal")
        not_applicable = sum(1 for s in steps if s.result == "not_applicable")
        
        device = session.query(Device).filter(Device.id == order.device_id).first()
        
        has_abnormal = abnormal > 0
        conclusion = "维保检查发现异常项，已现场处理并修复" if has_abnormal else "维保检查全部正常，设备运行状态良好"
        
        report_content = f"""
维保报告

设备名称：{device.device_name if device else ''}
设备编码：{device.device_code if device else ''}
设备类型：{device.device_type if device else ''}
工单编号：{order.order_no}
点检类型：{order.inspection_type}
开始时间：{order.started_at}
结束时间：{order.completed_at}

检查统计：
  总检查项：{total}
  正常项：{normal}
  异常项：{abnormal}
  不适用项：{not_applicable}

检查结论：{conclusion}

备注：{order.remark or '无'}
""".strip()
        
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
            not_applicable_items=not_applicable,
            conclusion=conclusion,
            report_content=report_content,
            audit_status="approved" if not has_abnormal else "pending",
            generated_by=order.assigned_to or 1,
        )
        session.add(record)
    
    session.commit()
    print(f"  ✅ 创建 {len(completed_orders)} 条维保记录")


def main():
    print("=" * 60)
    print("开始导入故障案例和工单种子数据...")
    print("=" * 60)
    
    session = Session()
    try:
        print("\n[1/4] 故障报告")
        seed_fault_reports(session)
        
        print("\n[2/4] 维修案例")
        seed_repair_cases(session)
        
        print("\n[3/4] 点检工单")
        seed_inspection_orders(session)
        
        print("\n[4/4] 维保记录")
        seed_maintenance_records(session)
        
        print("\n" + "=" * 60)
        print("✅ 种子数据导入完成！")
        print(f"  - 故障报告: {session.query(FaultReport).count()} 条")
        print(f"  - 维修案例: {session.query(RepairCase).count()} 条")
        print(f"  - 点检工单: {session.query(InspectionOrder).filter(InspectionOrder.order_no.like('INS-2026-%')).count()} 条")
        print(f"  - 维保记录: {session.query(MaintenanceRecord).count()} 条")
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
