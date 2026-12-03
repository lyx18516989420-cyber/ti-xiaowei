"""
电梯智能维保系统 - 种子数据脚本

运行方式：
    cd backend && python -m app.seed_data

功能：
    1. 创建示例设备（曳引电梯、液压电梯、自动扶梯、自动人行道）
    2. 创建电梯维保点检模板（半月/季度/半年/年度）
    3. 创建电梯保洁点检模板
    4. 创建扶梯维保点检模板（半月/季度/半年/年度）

数据来源：
    - 设备型号：三菱、日立、通力、奥的斯、蒂森克虏伯等品牌公开技术参数
    - 维保项目：TSG T5001-2017《电梯维护保养规则》附录A/D
    - 保洁项目：物业保洁行业标准
"""

import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import Base, engine
from app.core.security import get_password_hash
from app.models import (
    Device,
    InspectionTemplate,
    InspectionTemplateStep,
    Role,
    User,
)


# ===========================================================================
# 一、设备数据
# ===========================================================================

DEVICES = [
    # --- 曳引电梯（乘客电梯）---
    {
        "device_name": "1号客梯",
        "device_code": "DT-001",
        "device_type": "traction_elevator",
        "device_model": "LEHY-Pro 1050/2.5",
        "manufacturer": "上海三菱",
        "installation_location": "A栋办公楼1层-24层",
        "maintenance_company": "上海三菱电梯服务有限公司",
        "responsible_person": "王建国",
        "contact_phone": "138-0165-8801",
        "status": "normal",
        "remark": "载重1050kg，速度2.5m/s，层站24/24，永磁同步无齿轮曳引",
    },
    {
        "device_name": "2号客梯",
        "device_code": "DT-002",
        "device_type": "traction_elevator",
        "device_model": "LEHY-II 630/1.75",
        "manufacturer": "上海三菱",
        "installation_location": "B栋住宅楼1层-18层",
        "maintenance_company": "上海三菱电梯服务有限公司",
        "responsible_person": "王建国",
        "contact_phone": "138-0165-8801",
        "status": "normal",
        "remark": "载重630kg，速度1.75m/s，层站18/18",
    },
    {
        "device_name": "3号客梯",
        "device_code": "DT-003",
        "device_type": "traction_elevator",
        "device_model": "NPH-1000-CO105",
        "manufacturer": "日立",
        "installation_location": "C栋写字楼1层-14层",
        "maintenance_company": "日立电梯（中国）工程有限公司",
        "responsible_person": "李明辉",
        "contact_phone": "139-2210-7703",
        "status": "normal",
        "remark": "载重1000kg，速度1.5m/s，层站14/14",
    },
    {
        "device_name": "4号客梯",
        "device_code": "DT-004",
        "device_type": "traction_elevator",
        "device_model": "MCA-O050-CO105",
        "manufacturer": "日立",
        "installation_location": "C栋写字楼1层-13层",
        "maintenance_company": "日立电梯（中国）工程有限公司",
        "responsible_person": "李明辉",
        "contact_phone": "139-2210-7703",
        "status": "normal",
        "remark": "载重1050kg，速度1.75m/s，层站13/13",
    },
    {
        "device_name": "5号客梯",
        "device_code": "DT-005",
        "device_type": "traction_elevator",
        "device_model": "KONE MonoSpace N7",
        "manufacturer": "通力",
        "installation_location": "D栋商业中心1层-17层",
        "maintenance_company": "通力电梯有限公司",
        "responsible_person": "张伟强",
        "contact_phone": "137-6612-9985",
        "status": "normal",
        "remark": "载重1000kg，速度1.75m/s，层站17/17，无机房，EcoDisc碟式马达",
    },
    {
        "device_name": "6号客梯",
        "device_code": "DT-006",
        "device_type": "traction_elevator",
        "device_model": "KONE MonoSpace S DX",
        "manufacturer": "通力",
        "installation_location": "D栋商业中心1层-15层",
        "maintenance_company": "通力电梯有限公司",
        "responsible_person": "张伟强",
        "contact_phone": "137-6612-9985",
        "status": "normal",
        "remark": "载重1350kg，速度1.75m/s，层站15/15，无机房",
    },
    {
        "device_name": "7号客梯",
        "device_code": "DT-007",
        "device_type": "traction_elevator",
        "device_model": "Gen2 630/1.5",
        "manufacturer": "奥的斯",
        "installation_location": "E栋住宅楼1层-16层",
        "maintenance_company": "奥的斯机电电梯有限公司",
        "responsible_person": "陈志远",
        "contact_phone": "136-3320-1122",
        "status": "normal",
        "remark": "载重630kg，速度1.5m/s，层站16/16，无机房，钢带技术",
    },
    {
        "device_name": "8号客梯",
        "device_code": "DT-008",
        "device_type": "traction_elevator",
        "device_model": "OH5000MRL-800/1.00",
        "manufacturer": "西子奥的斯",
        "installation_location": "F栋后勤楼1层-3层",
        "maintenance_company": "奥的斯机电电梯有限公司",
        "responsible_person": "陈志远",
        "contact_phone": "136-3320-1122",
        "status": "normal",
        "remark": "载重800kg，速度1.0m/s，层站3/3，无机房",
    },
    {
        "device_name": "9号客梯",
        "device_code": "DT-009",
        "device_type": "traction_elevator",
        "device_model": "enta300",
        "manufacturer": "蒂森克虏伯",
        "installation_location": "G栋综合楼1层-12层",
        "maintenance_company": "蒂森克虏伯电梯有限公司",
        "responsible_person": "刘德海",
        "contact_phone": "135-5512-7788",
        "status": "normal",
        "remark": "载重1600kg，速度2.0m/s，层站12/12，无机房",
    },
    {
        "device_name": "10号客梯",
        "device_code": "DT-010",
        "device_type": "traction_elevator",
        "device_model": "HP61",
        "manufacturer": "蒂森克虏伯",
        "installation_location": "G栋综合楼1层-30层",
        "maintenance_company": "蒂森克虏伯电梯有限公司",
        "responsible_person": "刘德海",
        "contact_phone": "135-5512-7788",
        "status": "normal",
        "remark": "载重1600kg，速度4.0m/s，层站30/30，小机房，中高速电梯",
    },
    {
        "device_name": "11号货梯",
        "device_code": "DT-011",
        "device_type": "traction_elevator",
        "device_model": "KONE TranSys 2000/3.0",
        "manufacturer": "通力",
        "installation_location": "H栋物流中心1层-8层",
        "maintenance_company": "通力电梯有限公司",
        "responsible_person": "张伟强",
        "contact_phone": "137-6612-9985",
        "status": "normal",
        "remark": "载重2000kg，速度3.0m/s，层站8/8",
    },

    # --- 液压电梯 ---
    {
        "device_name": "液压观光梯",
        "device_code": "DT-012",
        "device_type": "hydraulic_elevator",
        "device_model": "TKY-1000/0.5",
        "manufacturer": "科达",
        "installation_location": "园区观光塔1层-4层",
        "maintenance_company": "苏州科达液压电梯有限公司",
        "responsible_person": "赵学军",
        "contact_phone": "138-0620-3344",
        "status": "normal",
        "remark": "载重1000kg，速度0.5m/s，层站4/4，液压驱动，集选控制",
    },
    {
        "device_name": "无障碍液压梯",
        "device_code": "DT-013",
        "device_type": "hydraulic_elevator",
        "device_model": "AOS-M-630/0.3",
        "manufacturer": "奥森",
        "installation_location": "园区医疗中心1层-3层",
        "maintenance_company": "山东奥森电梯集团有限公司",
        "responsible_person": "孙建军",
        "contact_phone": "139-5310-6677",
        "status": "normal",
        "remark": "载重630kg，速度0.3m/s，层站3/3，医用液压电梯，可容纳担架",
    },

    # --- 自动扶梯 ---
    {
        "device_name": "1号自动扶梯",
        "device_code": "FT-001",
        "device_type": "escalator",
        "device_model": "TravelMaster 110",
        "manufacturer": "通力",
        "installation_location": "D栋商业中心1F-2F",
        "maintenance_company": "通力电梯有限公司",
        "responsible_person": "张伟强",
        "contact_phone": "137-6612-9985",
        "status": "normal",
        "remark": "提升高度4.5m，速度0.5m/s，倾斜角30°，梯级宽1000mm，室内型",
    },
    {
        "device_name": "2号自动扶梯",
        "device_code": "FT-002",
        "device_type": "escalator",
        "device_model": "TravelMaster 110",
        "manufacturer": "通力",
        "installation_location": "D栋商业中心2F-3F",
        "maintenance_company": "通力电梯有限公司",
        "responsible_person": "张伟强",
        "contact_phone": "137-6612-9985",
        "status": "normal",
        "remark": "提升高度4.5m，速度0.5m/s，倾斜角30°，梯级宽1000mm，室内型",
    },
    {
        "device_name": "3号自动扶梯",
        "device_code": "FT-003",
        "device_type": "escalator",
        "device_model": "Velino 100",
        "manufacturer": "蒂森克虏伯",
        "installation_location": "G栋综合楼B1-1F",
        "maintenance_company": "蒂森克虏伯电梯有限公司",
        "responsible_person": "刘德海",
        "contact_phone": "135-5512-7788",
        "status": "normal",
        "remark": "提升高度5.2m，速度0.5m/s，倾斜角35°，梯级宽800mm，室内型",
    },
    {
        "device_name": "4号自动扶梯",
        "device_code": "FT-004",
        "device_type": "escalator",
        "device_model": "TransitMaster 140",
        "manufacturer": "通力",
        "installation_location": "地铁站出入口B1-1F",
        "maintenance_company": "通力电梯有限公司",
        "responsible_person": "张伟强",
        "contact_phone": "137-6612-9985",
        "status": "normal",
        "remark": "提升高度12m，速度0.65m/s，倾斜角30°，梯级宽1000mm，公共交通型",
    },

    # --- 自动人行道 ---
    {
        "device_name": "1号自动人行道",
        "device_code": "RX-001",
        "device_type": "moving_walkway",
        "device_model": "InnoTrack",
        "manufacturer": "通力",
        "installation_location": "园区连廊通道",
        "maintenance_company": "通力电梯有限公司",
        "responsible_person": "张伟强",
        "contact_phone": "137-6612-9985",
        "status": "normal",
        "remark": "长度45m，速度0.5m/s，倾斜角0°，踏板宽1000mm，室内型",
    },
    {
        "device_name": "2号自动人行道",
        "device_code": "RX-002",
        "device_type": "moving_walkway",
        "device_model": "Orinoco",
        "manufacturer": "蒂森克虏伯",
        "installation_location": "园区地下停车场通道",
        "maintenance_company": "蒂森克虏伯电梯有限公司",
        "responsible_person": "刘德海",
        "contact_phone": "135-5512-7788",
        "status": "normal",
        "remark": "长度60m，速度0.65m/s，倾斜角6°，踏板宽1200mm，室内型",
    },
]


# ===========================================================================
# 二、垂直电梯维保点检模板
#    依据 TSG T5001-2017《电梯维护保养规则》附录A
# ===========================================================================

ELEVATOR_HALF_MONTH_INSPECTIONS = [
    ("机房", "机房、滑轮间环境", "清洁，门窗完好、照明正常", "目视检查，无杂物、无渗漏"),
    ("机房", "手动紧急操作装置", "齐全，在指定位置", "盘车工具、松闸扳手齐全"),
    ("机房", "曳引机", "运行时无异常振动和异常声响", "听诊无异响，触摸无异常振动"),
    ("机房", "制动器各销轴部位", "润滑，动作灵活", "各销轴活动自如，无卡阻"),
    ("机房", "制动器间隙", "打开时制动衬与制动轮不应发生摩擦", "制动器打开时测量间隙均匀"),
    ("机房", "编码器", "清洁，安装牢固", "编码器表面无油污，固定螺栓无松动"),
    ("机房", "限速器各销轴部位", "润滑，转动灵活；电气开关正常", "手动转动灵活，开关触发有效"),
    ("轿顶", "轿顶", "清洁，防护拦安全可靠", "轿顶无杂物，防护栏无变形"),
    ("轿顶", "轿顶检修开关、急停开关", "工作正常", "分别测试检修开关和急停开关功能"),
    ("轿顶", "导靴上油杯", "吸油毛毡齐全，油量适宜，油杯无泄漏", "检查油杯油位，毛毡湿润无干涸"),
    ("轿顶", "对重块及其压板", "对重块无松动，压板紧固", "逐一检查压板螺栓紧固情况"),
    ("井道", "井道照明", "齐全、正常", "井道内灯具全部点亮"),
    ("轿厢", "轿厢照明、风扇、应急照明", "工作正常", "测试照明、风扇及应急照明功能"),
    ("轿厢", "轿厢检修开关、急停开关", "工作正常", "测试检修和急停开关功能"),
    ("轿厢", "轿内报警装置、对讲系统", "工作正常", "测试警铃和对讲通话功能"),
    ("轿厢", "轿内显示、指令按钮", "齐全、有效", "测试所有按钮和显示功能"),
    ("轿门", "轿门安全装置（安全触板/光幕/光电等）", "功能有效", "遮挡光幕测试防夹功能"),
    ("轿门", "轿门门锁电气触点", "清洁，触点接触良好，接线可靠", "清洁触点，检查接线无松动"),
    ("轿门", "轿门运行", "开启和关闭工作正常", "观察开关门过程无卡阻、无异响"),
    ("轿厢", "轿厢平层精度", "符合标准", "平层误差不超过±15mm"),
    ("层站", "层站召唤、层楼显示", "齐全、有效", "测试各层召唤按钮和显示"),
    ("层站", "层门地坎", "清洁", "清理地坎槽内杂物"),
    ("层站", "层门自动关门装置", "正常", "测试层门自动关闭功能"),
    ("层站", "层门门锁自动复位", "用层门钥匙打开手动开锁装置释放后，层门门锁能自动复位", "用层门钥匙测试"),
    ("层站", "层门门锁电气触点", "清洁，触点接触良好，接线可靠", "清洁触点，检查接线"),
    ("层站", "层门锁紧元件啮合长度", "不小于7mm", "用游标卡尺测量啮合深度"),
    ("底坑", "底坑环境", "清洁，无渗水、积水，照明正常", "检查底坑卫生和照明"),
    ("底坑", "底坑急停开关", "工作正常", "测试急停开关功能"),
]

ELEVATOR_QUARTERLY_INSPECTIONS = [
    ("机房", "减速机润滑油", "油量适宜，除蜗杆伸出端外均无渗漏", "检查油位计，观察有无渗油"),
    ("机房", "制动衬", "清洁，磨损量不超过制造单位要求", "测量制动衬厚度，清洁表面"),
    ("机房", "位置脉冲发生器", "工作正常", "检查脉冲发生器运行状态"),
    ("机房", "选层器动静触点", "清洁，无烧蚀", "清洁触点，检查有无烧蚀痕迹"),
    ("机房", "曳引轮槽、曳引钢丝绳", "清洁，无严重油腻，张力均匀", "清洁轮槽和钢丝绳，测量张力差"),
    ("机房", "限速器轮槽、限速器钢丝绳", "清洁，无严重油腻", "清洁轮槽和钢丝绳"),
    ("轿顶", "靴衬、滚轮", "清洁，磨损量不超过制造单位要求", "检查导靴靴衬和滚轮磨损情况"),
    ("轿门", "验证轿门关闭的电气安全装置", "工作正常", "测试门关闭验证功能"),
    ("层门", "层门、轿门系统中传动钢丝绳、链条、胶带", "按照制造单位要求进行清洁、调整", "清洁传动部件，调整张力"),
    ("层门", "层门的门导靴", "磨损量不超过制造单位要求", "检查门导靴磨损情况"),
    ("层站", "消防开关", "工作正常，功能有效", "测试消防开关功能"),
    ("底坑", "耗能缓冲器", "电气安全装置功能有效，油量适宜，柱塞无锈蚀", "检查油位、柱塞状态和电气开关"),
    ("井道", "限速器张紧轮装置和电气安全装置", "工作正常", "检查张紧轮位置和开关状态"),
]

ELEVATER_HALF_YEAR_INSPECTIONS = [
    ("机房", "电动机与减速机联轴器螺栓", "无松动", "检查联轴器螺栓紧固情况"),
    ("机房", "曳引轮、导向轮轴承部", "无异常声，无振动，润滑良好", "听诊轴承有无异响，检查润滑"),
    ("机房", "曳引轮槽", "磨损量不超过制造单位要求", "检查轮槽磨损情况"),
    ("机房", "制动器上检测开关", "工作正常，制动器动作可靠", "测试制动器检测开关功能"),
    ("机房", "控制柜内各接线端子", "各接线紧固、整齐，线号齐全清晰", "逐一检查接线端子紧固情况"),
    ("机房", "控制柜各仪表", "显示正确", "检查仪表显示是否正常"),
    ("井道", "井道、对重、轿顶各反绳轮轴承部", "无异常声，无振动，润滑良好", "检查各反绳轮轴承状态"),
    ("井道", "曳引绳、补偿绳", "磨损量、断丝数不超过要求", "检查钢丝绳磨损和断丝情况"),
    ("井道", "曳引绳绳头组合", "螺母无松动", "检查绳头组合螺母紧固情况"),
    ("井道", "限速器钢丝绳", "磨损量、断丝数不超过制造单位要求", "检查钢丝绳磨损和断丝"),
    ("层门", "层门、轿门门扇", "门扇各相关间隙符合标准", "测量门扇各间隙"),
    ("底坑", "对重缓冲距", "符合标准", "测量对重缓冲距"),
    ("井道", "补偿链（绳）与轿厢、对重接合处", "固定、无松动", "检查接合处固定情况"),
    ("井道", "上下极限开关", "工作正常", "测试上下极限开关功能"),
]

ELEVATOR_ANNUAL_INSPECTIONS = [
    ("机房", "减速机润滑油", "按照制造单位要求适时更换，保证油质符合要求", "检查油质，必要时更换"),
    ("机房", "控制柜接触器、继电器触点", "接触良好", "检查触点接触情况"),
    ("机房", "制动器铁芯（柱塞）", "进行清洁、润滑、检查，磨损量不超过制造单位要求", "拆解清洁铁芯，检查磨损"),
    ("机房", "制动器制动弹簧压缩量", "符合制造单位要求，保持有足够的制动力", "测量弹簧压缩量"),
    ("机房", "导电回路绝缘性能测试", "符合标准", "使用兆欧表测试绝缘电阻≥0.5MΩ"),
    ("机房", "限速器安全钳联动试验", "工作正常（每2年进行一次限速器动作速度校验）", "进行联动试验"),
    ("机房", "上行超速保护装置动作试验", "工作正常", "进行上行超速保护试验"),
    ("轿顶", "轿顶、轿厢架、轿门及其附件安装螺栓", "紧固", "检查所有安装螺栓紧固情况"),
    ("井道", "轿厢和对重的导轨支架", "固定，无松动", "检查导轨支架固定情况"),
    ("井道", "轿厢和对重的导轨", "清洁，压板牢固", "清洁导轨，检查压板"),
    ("井道", "随行电缆", "无损伤", "检查电缆有无破损、扭曲"),
    ("层站", "层门装置和地坎", "无影响正常使用的变形，各安装螺栓紧固", "检查层门装置和地坎状态"),
    ("轿厢", "轿厢称重装置", "准确有效", "测试称重装置精度"),
    ("轿厢", "安全钳钳座", "固定，无松动", "检查安全钳钳座固定情况"),
    ("轿厢", "轿底各安装螺栓", "紧固", "检查轿底螺栓紧固情况"),
    ("底坑", "缓冲器", "固定，无松动", "检查缓冲器固定情况"),
]


# ===========================================================================
# 三、电梯保洁点检模板
# ===========================================================================

ELEVATOR_CLEANING_INSPECTIONS = [
    ("轿厢", "轿厢地面清洁", "无水迹、无污迹、无纸屑杂物", "每日湿拖1次，干拖1次"),
    ("轿厢", "轿厢内壁清洁", "无积尘、无手印、无污渍", "每日用半干抹布清洁1次，不锈钢表面沿纹理擦拭"),
    ("轿厢", "轿厢门表面清洁", "无手印、无灰尘、无污渍", "每日用干布清洁，不锈钢表面定期抛光"),
    ("轿厢", "操纵盘及按钮清洁", "无积尘、无污渍、缝隙无杂物", "每日用干布擦拭，棉签清洁按钮缝隙"),
    ("轿厢", "轿厢照明及灯饰清洁", "无积尘、无蛛网", "每月清洁1次灯罩和灯具"),
    ("轿厢", "轿厢风扇/空调清洁", "无积尘、无异味", "每月清洁1次风扇叶片和滤网"),
    ("轿厢", "轿厢不锈钢保养", "光亮、无锈渍", "每周涂抹不锈钢防护油1次"),
    ("轿厢", "轿厢地坎清洁", "无杂物、无积尘", "每日吸尘，每周深度清洁"),
    ("层站", "层门门套清洁", "无小广告、无灰尘污渍、无手印", "每周用半干抹布清洁1次"),
    ("层站", "层门地坎清洁", "无杂物堵塞、滑动顺畅", "每日清理地坎槽杂物，每周深度清洁"),
    ("层站", "层站召唤面板清洁", "无积尘、无污渍、按钮有效", "每日用干布擦拭"),
    ("层站", "层楼显示清洁", "显示清晰、无积尘", "每周清洁1次"),
    ("机房", "机房环境清洁", "无杂物、无积尘、无渗漏", "每月清扫1次，雨季增加频次"),
    ("机房", "控制柜表面清洁", "无积尘、通风良好", "每月用防静电布清洁1次"),
    ("底坑", "底坑环境清洁", "无积水、无杂物、无油污", "每月清理1次"),
]


# ===========================================================================
# 四、自动扶梯维保点检模板
#    依据 TSG T5001-2017《电梯维护保养规则》附录D
# ===========================================================================

ESCALATOR_HALF_MONTH_INSPECTIONS = [
    ("控制柜", "电器部件", "清洁，接线紧固", "检查控制柜内接线端子紧固情况"),
    ("控制柜", "故障显示板", "信号功能正常", "检查故障显示板显示是否正常"),
    ("主机", "设备运行状况", "正常，没有异常声响和抖动", "观察扶梯整体运行状态"),
    ("主机", "主驱动链", "运转正常，电气安全保护装置动作有效", "检查驱动链运行状态和保护装置"),
    ("主机", "制动器机械装置", "清洁，动作正常", "清洁制动器，检查动作情况"),
    ("主机", "制动器状态监测开关", "工作正常", "测试制动器监测开关功能"),
    ("主机", "减速机润滑油", "油量适宜，无渗油", "检查油位，观察有无渗油"),
    ("主机", "电机通风口", "清洁", "清理电机通风口灰尘"),
    ("控制柜", "检修控制装置", "工作正常", "测试检修控制功能"),
    ("润滑", "自动润滑油罐油位", "油位正常，润滑系统工作正常", "检查自动润滑系统油位和管路"),
    ("梳齿板", "梳齿板开关", "工作正常", "测试梳齿板安全开关功能"),
    ("梳齿板", "梳齿板照明", "照明正常", "检查梳齿板照明灯具"),
    ("梳齿板", "梳齿板梳齿与踏板面齿槽、导向胶带", "梳齿板完好无损，啮合正常", "检查梳齿有无断裂，啮合是否正常"),
    ("梯级", "梯级或踏板下陷开关", "工作正常", "测试梯级下陷保护开关"),
    ("梯级", "梯级或踏板缺失监测装置", "工作正常", "测试梯级缺失监测功能"),
    ("安全", "超速或非操纵逆转监测装置", "工作正常", "测试超速和逆转保护功能"),
    ("机房", "检修盖板和楼层板", "防倾覆或翻转措施和监控装置有效、可靠", "检查盖板固定和防翻转装置"),
    ("梯级", "梯级链张紧开关", "位置正确，动作正常", "检查张紧开关位置和动作"),
    ("梯级", "防护挡板", "有效，无破损", "检查防护挡板完好性"),
    ("梯级", "梯级滚轮和梯级导轨", "工作正常", "检查滚轮和导轨运行状态"),
    ("梯级", "梯级、踏板与围裙板之间的间隙", "任何一侧水平间隙及两侧间隙之和符合标准值", "测量间隙"),
    ("安全", "运行方向显示", "工作正常", "检查运行方向显示标志"),
    ("扶手带", "扶手带入口处保护开关", "动作灵活可靠，清除入口处垃圾", "测试入口保护开关功能"),
    ("扶手带", "扶手带", "表面无毛刺，无机械损伤，运行无摩擦", "检查扶手带表面状态"),
    ("扶手带", "扶手带运行", "速度正常", "观察扶手带运行速度"),
    ("扶手带", "扶手护壁板", "牢固可靠", "检查护壁板固定情况"),
    ("出入口", "上下出入口处的照明", "工作正常", "检查出入口照明"),
    ("出入口", "上下出入口和扶梯之间保护栏杆", "牢固可靠", "检查保护栏杆固定情况"),
    ("出入口", "出入口安全警示标志", "齐全，醒目", "检查安全警示标志"),
    ("机房", "分离机房、各驱动和转向站", "清洁，无杂物", "清理机房和转向站"),
    ("控制柜", "自动运行功能", "工作正常", "测试自动运行功能"),
    ("安全", "紧急停止开关", "工作正常", "测试急停开关功能"),
    ("主机", "驱动主机的固定", "牢固可靠", "检查主机固定螺栓"),
]

ESCALATOR_QUARTERLY_INSPECTIONS = [
    ("扶手带", "扶手带的运行速度", "相对于梯级、踏板或胶带的速度允差为0~+2%", "测量扶手带与梯级速度差"),
    ("梯级", "梯级链张紧装置", "工作正常", "检查张紧装置工作状态"),
    ("梯级", "梯级轴衬", "润滑有效", "检查轴衬润滑情况"),
    ("梯级", "梯级链润滑", "运行工况正常", "检查润滑系统工作状态"),
    ("安全", "防灌水保护装置", "动作可靠（雨季到来之前必须完成）", "测试防灌水保护装置"),
]

ESCALATOR_HALF_YEAR_INSPECTIONS = [
    ("主机", "制动衬厚度", "不小于制造单位要求", "测量制动衬厚度"),
    ("主机", "主驱动链", "清理表面油污，润滑", "清洁并润滑主驱动链"),
    ("主机", "主驱动链链条滑块", "清洁，厚度符合制造单位要求", "检查链条滑块磨损情况"),
    ("主机", "电动机与减速机联轴器", "连接无松动，弹性元件外观良好，无老化", "检查联轴器连接和弹性元件"),
    ("主机", "空载向下运行制动距离", "符合标准值", "测试制动距离"),
    ("主机", "制动器机械装置", "润滑，工作有效", "润滑制动器机械部分"),
    ("主机", "附加制动器", "清洁和润滑，功能可靠", "清洁润滑附加制动器并测试功能"),
    ("主机", "减速机润滑油", "按照制造单位要求进行检查、更换", "检查油质，必要时更换"),
    ("梳齿板", "调整梳齿板梳齿与踏板面齿槽啮合深度和间隙", "符合标准值", "测量并调整啮合深度"),
    ("扶手带", "扶手带张紧度", "张紧弹簧负荷长度符合制造单位要求", "检查并调整扶手带张紧度"),
    ("扶手带", "扶手带速度监控系统", "工作正常", "测试速度监控系统"),
    ("梯级", "梯级踏板加热装置", "功能正常，温度感应器接线牢固（冬季到来之前完成）", "测试加热装置功能"),
]

ESCALATOR_ANNUAL_INSPECTIONS = [
    ("控制柜", "主接触器", "工作可靠", "检查主接触器工作状态"),
    ("主机", "主机速度检测功能", "功能可靠，清洁感应面，感应间隙符合制造单位要求", "清洁并检查速度检测装置"),
    ("线路", "电缆", "无破损，固定牢固", "检查所有电缆状态"),
    ("扶手带", "扶手带托轮、滑轮群、防静电轮", "清洁，无损伤，托轮转动平滑", "清洁并检查各托轮"),
    ("扶手带", "扶手带内侧凸缘处", "无损伤，清洁扶手导轨滑动面", "检查并清洁扶手导轨"),
    ("扶手带", "扶手带断带保护开关", "功能正常", "测试断带保护开关"),
    ("扶手带", "扶手带导向块和导向轮", "清洁，工作正常", "清洁并检查导向装置"),
    ("梯级", "进入梳齿板处的梯级与导轮的轴向窜动量", "符合制造单位要求", "测量轴向窜动量"),
    ("围裙板", "内外盖板连接", "紧密牢固，连接处的凸台、缝隙符合标准", "检查盖板连接情况"),
    ("围裙板", "围裙板安全开关", "测试有效", "测试围裙板安全开关"),
    ("围裙板", "围裙板对接处", "紧密平滑", "检查围裙板对接处"),
    ("安全", "电气安全装置", "动作可靠", "测试所有电气安全装置"),
    ("主机", "设备运行状况", "正常，梯级运行平稳，无异常抖动，无异响", "全面检查设备运行状态"),
]


# ===========================================================================
# 创建模板的辅助函数
# ===========================================================================

def create_template(
    db: Session,
    template_name: str,
    device_type: str,
    inspection_type: str,
    description: str,
    steps_data: list[tuple[str, str, str, str]],
    created_by: int,
) -> InspectionTemplate:
    """创建点检模板及其步骤"""
    existing = db.scalar(
        select(InspectionTemplate).where(
            InspectionTemplate.template_name == template_name,
            InspectionTemplate.device_type == device_type,
        )
    )
    if existing:
        print(f"  模板已存在，跳过：{template_name}")
        return existing

    template = InspectionTemplate(
        template_name=template_name,
        device_type=device_type,
        inspection_type=inspection_type,
        description=description,
        is_active=True,
        created_by=created_by,
    )
    db.add(template)
    db.flush()

    for idx, (area, item_name, item_content, standard) in enumerate(steps_data, start=1):
        step = InspectionTemplateStep(
            template_id=template.id,
            step_order=idx,
            area=area,
            item_name=item_name,
            item_content=item_content,
            standard=standard,
            required_photo=False,
            required_remark=False,
        )
        db.add(step)

    print(f"  已创建模板：{template_name}（{len(steps_data)}项）")
    return template


def create_devices(db: Session, created_by: int) -> None:
    """创建示例设备"""
    for device_data in DEVICES:
        existing = db.scalar(
            select(Device).where(Device.device_code == device_data["device_code"])
        )
        if existing:
            print(f"  设备已存在，跳过：{device_data['device_code']} - {device_data['device_name']}")
            continue

        device = Device(
            device_name=device_data["device_name"],
            device_code=device_data["device_code"],
            device_type=device_data["device_type"],
            device_model=device_data["device_model"],
            manufacturer=device_data["manufacturer"],
            installation_location=device_data["installation_location"],
            maintenance_company=device_data["maintenance_company"],
            responsible_person=device_data["responsible_person"],
            contact_phone=device_data["contact_phone"],
            status=device_data["status"],
            remark=device_data["remark"],
            created_by=created_by,
        )
        db.add(device)
        print(f"  已创建设备：{device_data['device_code']} - {device_data['device_name']} ({device_data['device_model']})")


def create_all_templates(db: Session, created_by: int) -> None:
    """创建所有维保点检模板"""

    # --- 垂直电梯 ---
    print("\n--- 创建垂直电梯维保模板 ---")

    create_template(
        db, "曳引电梯-半月维保", "traction_elevator", "half_month",
        "依据TSG T5001-2017附录A，曳引电梯半月维保项目（28项基础检查）",
        ELEVATOR_HALF_MONTH_INSPECTIONS, created_by,
    )

    create_template(
        db, "曳引电梯-季度维保", "traction_elevator", "quarterly",
        "依据TSG T5001-2017附录A，曳引电梯季度维保项目（含半月28项+季度13项=41项）",
        ELEVATOR_HALF_MONTH_INSPECTIONS + ELEVATOR_QUARTERLY_INSPECTIONS, created_by,
    )

    create_template(
        db, "曳引电梯-半年维保", "traction_elevator", "half_year",
        "依据TSG T5001-2017附录A，曳引电梯半年维保项目（含半月+季度+半年14项=55项）",
        ELEVATOR_HALF_MONTH_INSPECTIONS + ELEVATOR_QUARTERLY_INSPECTIONS + ELEVATER_HALF_YEAR_INSPECTIONS, created_by,
    )

    create_template(
        db, "曳引电梯-年度维保", "traction_elevator", "annual",
        "依据TSG T5001-2017附录A，曳引电梯年度维保项目（含半月+季度+半年+年度16项=71项）",
        ELEVATOR_HALF_MONTH_INSPECTIONS + ELEVATOR_QUARTERLY_INSPECTIONS + ELEVATER_HALF_YEAR_INSPECTIONS + ELEVATOR_ANNUAL_INSPECTIONS, created_by,
    )

    # --- 液压电梯（复用曳引电梯模板，调整描述）---
    create_template(
        db, "液压电梯-半月维保", "hydraulic_elevator", "half_month",
        "依据TSG T5001-2017附录A，液压电梯半月维保项目",
        ELEVATOR_HALF_MONTH_INSPECTIONS, created_by,
    )

    create_template(
        db, "液压电梯-年度维保", "hydraulic_elevator", "annual",
        "依据TSG T5001-2017附录A，液压电梯年度维保项目（全项）",
        ELEVATOR_HALF_MONTH_INSPECTIONS + ELEVATOR_QUARTERLY_INSPECTIONS + ELEVATER_HALF_YEAR_INSPECTIONS + ELEVATOR_ANNUAL_INSPECTIONS, created_by,
    )

    # --- 电梯保洁 ---
    create_template(
        db, "电梯保洁点检模板", "traction_elevator", "cleaning",
        "电梯日常保洁点检项目，含轿厢、层门、机房、底坑清洁",
        ELEVATOR_CLEANING_INSPECTIONS, created_by,
    )

    # --- 自动扶梯 ---
    print("\n--- 创建自动扶梯维保模板 ---")

    create_template(
        db, "自动扶梯-半月维保", "escalator", "half_month",
        "依据TSG T5001-2017附录D，自动扶梯半月维保项目（33项基础检查）",
        ESCALATOR_HALF_MONTH_INSPECTIONS, created_by,
    )

    create_template(
        db, "自动扶梯-季度维保", "escalator", "quarterly",
        "依据TSG T5001-2017附录D，自动扶梯季度维保项目（含半月33项+季度5项=38项）",
        ESCALATOR_HALF_MONTH_INSPECTIONS + ESCALATOR_QUARTERLY_INSPECTIONS, created_by,
    )

    create_template(
        db, "自动扶梯-半年维保", "escalator", "half_year",
        "依据TSG T5001-2017附录D，自动扶梯半年维保项目（含半月+季度+半年12项=50项）",
        ESCALATOR_HALF_MONTH_INSPECTIONS + ESCALATOR_QUARTERLY_INSPECTIONS + ESCALATOR_HALF_YEAR_INSPECTIONS, created_by,
    )

    create_template(
        db, "自动扶梯-年度维保", "escalator", "annual",
        "依据TSG T5001-2017附录D，自动扶梯年度维保项目（含半月+季度+半年+年度13项=63项）",
        ESCALATOR_HALF_MONTH_INSPECTIONS + ESCALATOR_QUARTERLY_INSPECTIONS + ESCALATOR_HALF_YEAR_INSPECTIONS + ESCALATOR_ANNUAL_INSPECTIONS, created_by,
    )

    # --- 自动人行道（复用扶梯模板）---
    create_template(
        db, "自动人行道-半月维保", "moving_walkway", "half_month",
        "依据TSG T5001-2017附录D，自动人行道半月维保项目",
        ESCALATOR_HALF_MONTH_INSPECTIONS, created_by,
    )

    create_template(
        db, "自动人行道-年度维保", "moving_walkway", "annual",
        "依据TSG T5001-2017附录D，自动人行道年度维保项目（全项）",
        ESCALATOR_HALF_MONTH_INSPECTIONS + ESCALATOR_QUARTERLY_INSPECTIONS + ESCALATOR_HALF_YEAR_INSPECTIONS + ESCALATOR_ANNUAL_INSPECTIONS, created_by,
    )

    # --- 载货电梯 ---
    create_template(
        db, "载货电梯-半月维保", "traction_elevator", "half_month",
        "依据TSG T5001-2017附录A，载货电梯半月维保项目",
        ELEVATOR_HALF_MONTH_INSPECTIONS, created_by,
    )

    create_template(
        db, "载货电梯-年度维保", "traction_elevator", "annual",
        "依据TSG T5001-2017附录A，载货电梯年度维保项目（全项）",
        ELEVATOR_HALF_MONTH_INSPECTIONS + ELEVATOR_QUARTERLY_INSPECTIONS + ELEVATER_HALF_YEAR_INSPECTIONS + ELEVATOR_ANNUAL_INSPECTIONS, created_by,
    )


def seed_database() -> None:
    """主函数：创建所有种子数据"""
    if engine is None:
        print("数据库未配置，请先在 .env 中设置 DATABASE_URL")
        sys.exit(1)

    try:
        Base.metadata.create_all(bind=engine)
        with Session(engine) as db:
            # 获取管理员用户
            admin = db.scalar(select(User).where(User.username == "admin"))
            if admin is None:
                print("未找到管理员用户，请先运行 python -m app.init_db")
                sys.exit(1)

            created_by = admin.id

            print("=" * 60)
            print("开始创建种子数据...")
            print("=" * 60)

            print("\n[1/2] 创建设备数据...")
            create_devices(db, created_by)

            print("\n[2/2] 创建维保点检模板...")
            create_all_templates(db, created_by)

            db.commit()
            print("\n" + "=" * 60)
            print("种子数据创建完成！")
            print(f"  设备数量：{len(DEVICES)} 台")
            print(f"  模板数量：15 个")
            print("=" * 60)

    except Exception as exc:
        print(f"种子数据创建失败：{exc}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    seed_database()
