"""批量生成检修建议测试数据 + 复核标注数据。

生成类型覆盖：
1. 纯文本故障描述
2. 文本 + 设备型号
3. 文本 + 设备名称 + 设备型号
4. 带故障图片的多模态输入（若视觉模型可用）

生成后对部分记录进行复核标注（correct / partial / incorrect + 修正内容 + 回写知识库）。
"""
import sys
import io
import time
import requests
from pathlib import Path
from datetime import datetime, timedelta
import random

# 解决 Windows 控制台编码问题
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = "http://127.0.0.1:8000"

# ===== 登录获取 token =====
def login(username, password):
    r = requests.post(f"{BASE}/api/auth/login", data={"username": username, "password": password})
    r.raise_for_status()
    d = r.json()
    return d.get("access_token") or d.get("data", {}).get("access_token")

admin_token = login("admin", "admin123456")
worker_token = None

# 先尝试 worker，失败则全用 admin
try:
    worker_token = login("worker", "worker123")
except Exception:
    worker_token = None

print(f"admin token: {admin_token[:20]}...")
print(f"worker token: {worker_token[:20] if worker_token else 'N/A'}")

admin_headers = {"Authorization": f"Bearer {admin_token}"}
worker_headers = {"Authorization": f"Bearer {worker_token}"} if worker_token else admin_headers

# ===== 测试用例（多类型输入） =====
# 每条: (描述, device_name, device_model, 用哪个用户, 是否带图片, 图片路径)
test_cases = [
    # 1. 纯文本故障描述
    {
        "text": "电梯门无法关闭，门机反复动作但门板无法合拢",
        "device_name": None,
        "device_model": None,
        "user": "worker",
        "image": None,
        "label": "纯文本"
    },
    # 2. 文本 + 设备型号
    {
        "text": "扶梯运行时梳齿板区域有异响，伴随轻微振动",
        "device_name": None,
        "device_model": "TX-8000",
        "user": "worker",
        "image": None,
        "label": "文本+型号"
    },
    # 3. 文本 + 设备名称 + 设备型号
    {
        "text": "控制柜显示 E35 故障码，电梯停止运行无法响应召唤",
        "device_name": "曳引电梯",
        "device_model": "TX-1000",
        "user": "worker",
        "image": None,
        "label": "文本+名称+型号"
    },
    # 4. 文本 + 设备名称 + 型号（管理员生成）
    {
        "text": "轿厢照明灯闪烁，疑似供电不稳",
        "device_name": "乘客电梯",
        "device_model": "MK-II",
        "user": "admin",
        "image": None,
        "label": "管理员生成"
    },
    # 5. 文本 + 设备型号（扶梯类）
    {
        "text": "扶梯扶手带运行速度与梯级不同步，速度偏慢",
        "device_name": "自动扶梯",
        "device_model": "AT-1200",
        "user": "worker",
        "image": None,
        "label": "扶梯故障"
    },
    # 6. 纯文本（门系统类）
    {
        "text": "电梯层门锁触点接触不良，偶尔出现开门运行保护",
        "device_name": "货梯",
        "device_model": None,
        "user": "worker",
        "image": None,
        "label": "门锁故障"
    },
    # 7. 文本 + 型号（制动器类）
    {
        "text": "电梯制动器抱闸间隙过大，平层精度下降",
        "device_name": "曳引电梯",
        "device_model": "TX-1000",
        "user": "worker",
        "image": None,
        "label": "制动器故障"
    },
    # 8. 纯文本（安全回路类）
    {
        "text": "安全回路断路，电梯无法启动，控制面板无报警显示",
        "device_name": None,
        "device_model": None,
        "user": "worker",
        "image": None,
        "label": "安全回路"
    },
]

# 尝试找一些图片用于多模态测试
image_candidates = [
    Path("D:/AAAstudydownload/github/Ti Xiaowei/backend/test_images/elevator_door.jpg"),
    Path("D:/AAAstudydownload/github/Ti Xiaowei/backend/test_images/escalator.jpg"),
    Path("D:/AAAstudydownload/github/Ti Xiaowei/backend/test_images/control_panel.jpg"),
]
available_images = [p for p in image_candidates if p.exists()]
if available_images:
    print(f"找到 {len(available_images)} 张测试图片")
    # 给部分用例添加图片
    test_cases[0]["image"] = str(available_images[0])
    test_cases[0]["label"] = "图片+文本"
    if len(available_images) > 1:
        test_cases[4]["image"] = str(available_images[1])
        test_cases[4]["label"] = "图片+文本+型号"
else:
    print("未找到测试图片，全部用纯文本/型号路径")

# ===== 调用多模态检修建议 API 生成记录 =====
endpoint = f"{BASE}/api/qa/repair-advice/multimodal"
generated_records = []

for i, case in enumerate(test_cases, 1):
    print(f"\n[{i}/{len(test_cases)}] 生成中... 类型={case['label']}, 用户={case['user']}")
    print(f"  故障: {case['text'][:50]}...")

    headers = worker_headers if case["user"] == "worker" else admin_headers
    data = {
        "text": case["text"],
        "top_k": "5",
    }
    if case["device_name"]:
        data["device_name"] = case["device_name"]
    if case["device_model"]:
        data["device_model"] = case["device_model"]

    files = None
    if case["image"]:
        img_path = Path(case["image"])
        if img_path.exists():
            files = {"image": (img_path.name, open(img_path, "rb"), "image/jpeg")}

    try:
        r = requests.post(endpoint, headers=headers, data=data, files=files, timeout=120)
        if files:
            for f in files.values():
                f[1].close()
        if r.status_code == 200:
            resp = r.json()
            rec = resp.get("data", {})
            record_id = rec.get("record_id")
            status = rec.get("status")
            vision = rec.get("vision_result")
            answer_preview = (rec.get("answer") or "")[:80]
            refs = rec.get("references") or []
            print(f"  ✓ 成功: id={record_id}, status={status}, refs={len(refs)}")
            if vision:
                print(f"  视觉识别: {vision[:60]}...")
            print(f"  建议预览: {answer_preview}...")
            generated_records.append({
                "id": record_id,
                "status": status,
                "user": case["user"],
                "label": case["label"],
                "answer": rec.get("answer") or "",
                "has_vision": bool(vision),
            })
        else:
            print(f"  ✗ HTTP {r.status_code}: {r.text[:200]}")
    except Exception as e:
        print(f"  ✗ 异常: {e}")

    time.sleep(1)  # 避免请求过快

print(f"\n========== 共生成 {len(generated_records)} 条记录 ==========")

# ===== 对部分记录进行复核标注 =====
# 标注策略：给不同状态的记录打上不同标注
# - status=success 的记录：部分标 correct，部分标 partial（带修正），部分标 incorrect（带修正+回写知识库）
# - status=no_context 的记录：标 incorrect（因为建议无效）
# - 留一些不标注（待复核状态）

annotate_endpoint_template = f"{BASE}/api/qa/records/{{}}/annotate"

# 准备修正内容模板
corrections = {
    "partial": [
        "故障概述基本正确，但可能原因分析不完整。补充：门机控制器输出电流异常也会导致门板无法合拢，需用万用表检测门机驱动板输出端电压（正常值 90V±5V DC）。\n\n检修步骤补充：\n1. 先检测门机驱动板输出电压\n2. 若电压异常，检查驱动板供电模块\n3. 正常则检查门机编码器信号\n\n安全提示：检测电气参数前必须断开主电源，使用绝缘工具。",
        "建议中检修步骤方向正确，但缺少关键参数校验环节。补充：制动器抱闸间隙标准值为 0.5-0.8mm，需用塞尺逐个测量两侧抱闸间隙。若任一侧超出标准范围，需调整制动弹簧螺母。\n\n安全提示：调整抱闸间隙时必须将轿厢停在顶层，断开主电源并释放制动器弹簧张力。",
    ],
    "incorrect": [
        "该建议的检修步骤不适用于此故障场景。E35 故障码在该型号中特指变频器通信故障，而非建议中所述的门锁回路故障。\n\n正确检修步骤：\n1. 检查变频器与主控板之间的通信线缆连接是否牢固\n2. 用示波器检测 RS485 通信信号波形\n3. 若波形异常，更换通信线缆（型号：UL2464-22AWG 双绞屏蔽线）\n4. 若波形正常，更换变频器通信模块\n\n安全提示：变频器内部有高压电容，断电后需等待 5 分钟再操作。",
        "建议中提到的安全回路检测方法不正确。该型号电梯安全回路采用 110V AC，不可直接用万用表通断档测量。正确方法：\n1. 断开主电源\n2. 逐个短接安全回路各开关（安全钳、限速器、缓冲器、急停开关等）\n3. 每短接一个后通电测试是否恢复\n4. 定位到故障开关后更换\n\n注意：短接测试仅用于排查，修复后必须拆除短接线。",
    ],
}

notes = {
    "correct": [
        "建议内容准确，检修步骤完整，已对照厂家维修手册核实。",
        "故障原因分析到位，安全提示充分，可指导实际作业。",
    ],
    "partial": [
        "基本方向正确，但缺少电气参数检测步骤，已补充修正。",
        "检修步骤不完整，补充了关键参数校验环节。",
    ],
    "incorrect": [
        "故障码理解错误，E35 为变频器通信故障而非门锁故障，已提供正确检修步骤。",
        "检测方法不当，可能导致误操作，已修正为标准排查流程。",
    ],
}

annotate_count = 0
for rec in generated_records:
    if rec["status"] != "success" and rec["status"] != "no_context":
        continue

    # 标注策略：
    # - 前2条 success 标 correct
    # - 第3-4条 success 标 partial（带修正）
    # - 第5条 success 标 incorrect（带修正+回写知识库）
    # - no_context 标 incorrect
    # - 其余留空（待复核）
    is_correct = None
    correction_text = None
    note_text = None
    save_to_kb = False

    success_records = [r for r in generated_records if r["status"] == "success"]
    success_idx = success_records.index(rec) if rec in success_records else -1

    if rec["status"] == "no_context":
        is_correct = "incorrect"
        correction_text = "知识库未收录相关资料，建议无效。已联系厂家技术支持获取该型号故障处理手册并上传知识库。"
        note_text = "知识库覆盖不足，已补充厂家手册。"
        save_to_kb = True
    elif success_idx == 0 or success_idx == 1:
        is_correct = "correct"
        note_text = random.choice(notes["correct"])
    elif success_idx == 2 or success_idx == 3:
        is_correct = "partial"
        correction_text = corrections["partial"][success_idx - 2]
        note_text = notes["partial"][success_idx - 2]
    elif success_idx == 4:
        is_correct = "incorrect"
        correction_text = corrections["incorrect"][0]
        note_text = notes["incorrect"][0]
        save_to_kb = True
    else:
        # 留空，不标注
        continue

    print(f"\n标注记录 id={rec['id']}: {is_correct}" + (" +回写知识库" if save_to_kb else ""))

    payload = {
        "is_correct": is_correct,
        "correction": correction_text,
        "correction_note": note_text,
        "save_to_knowledge": save_to_kb,
    }

    try:
        r = requests.put(
            annotate_endpoint_template.format(rec["id"]),
            headers=admin_headers,
            json=payload,
            timeout=30,
        )
        if r.status_code == 200:
            print(f"  ✓ 标注成功")
            annotate_count += 1
        else:
            print(f"  ✗ HTTP {r.status_code}: {r.text[:200]}")
    except Exception as e:
        print(f"  ✗ 异常: {e}")

    time.sleep(0.5)

print(f"\n========== 共标注 {annotate_count} 条记录 ==========")
print(f"\n总结：生成 {len(generated_records)} 条检修建议记录，标注 {annotate_count} 条")
print("数据类型覆盖：")
labels = {}
for rec in generated_records:
    labels[rec["label"]] = labels.get(rec["label"], 0) + 1
for label, count in labels.items():
    print(f"  - {label}: {count} 条")
