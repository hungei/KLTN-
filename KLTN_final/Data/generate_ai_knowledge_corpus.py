import json
import re
import sys
import os
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

def main():
    kb_json_path = 'd:/data/phongvu_knowledge_base.json'
    out_dir = 'd:/data/ai_corpus'
    cards_dir = os.path.join(out_dir, 'markdown_cards')
    os.makedirs(cards_dir, exist_ok=True)

    print(f"Loading Knowledge Base from {kb_json_path} ...")
    with open(kb_json_path, 'r', encoding='utf-8') as f:
        products = json.load(f)

    # Index by SKU for fast lookup in text generation
    products_by_sku = {str(p.get('sku')): p for p in products}

    rag_documents = []
    qa_pairs = []
    graph_triplets = []

    print("Generating AI Knowledge Corpus (RAG, Q&A Pairs, Graph Triplets, Markdown Cards) ...")

    for p in products:
        sku = str(p.get('sku'))
        name = p.get('name', '')
        brand = p.get('brand', '')
        cat = p.get('category', '')
        price = p.get('price', 0)
        price_str = f"{price:,} VNĐ" if isinstance(price, (int, float)) and price > 0 else "Liên hệ"
        
        norm = p.get('normalized_specifications', {})
        stype = norm.get('type', 'Product')
        details = norm.get('details', {})

        kb = p.get('knowledge_base', {})
        uc = kb.get('use_case_knowledge', {})
        ck = kb.get('conceptual_knowledge', {})
        rk = kb.get('relational_knowledge', {})
        lk = kb.get('lifecycle_value_knowledge', {})

        primary_use_cases = ", ".join(uc.get('primary_use_cases', []))
        target_users = ", ".join(uc.get('target_user_segment', []))
        perf_tier = ck.get('performance_tier', '')
        key_concepts = ", ".join(ck.get('key_features_concepts', []))
        synergy_notes = rk.get('bottleneck_synergy_notes', '')

        # -------------------------------------------------------------
        # 1. RAG Text Document Passage Generation (Natural Language)
        # -------------------------------------------------------------
        doc_text = f"""[TRI THỨC PHẦN CỨNG MAY TÍNH - PHONG VŨ]
Tên sản phẩm: {name}
Mã SKU: {sku}
Thương hiệu: {brand}
Phân loại thiết bị: {stype} ({cat})
Giá bán tham khảo: {price_str}
Phân cấp hiệu năng: {perf_tier}

1. MÔ TẢ & ĐỊNH VỊ TRI THỨC:
Sản phẩm {name} của hãng {brand} thuộc phân cấp hiệu năng {perf_tier}. Đây là giải pháp phần cứng được thiết kế dành riêng cho nhóm người dùng {target_users}, đáp ứng xuất sắc các nhu cầu công việc như: {primary_use_cases}.

2. THÔNG SỐ VÀ CÔNG NGHỆ CỐT LÕI:
- Công nghệ tích hợp chính: {key_concepts}.
- Cấu hình thông số chi tiết: {json.dumps(details, ensure_ascii=False)}.

3. QUY TẮC TƯƠNG THÍCH VÀ PHỐI GHÉP LINH KIỆN:
- Chuẩn cắm / Chân cắm chuẩn: {rk.get('socket_ram_standard', 'Chuẩn giao tiếp tiêu chuẩn')}.
- Lời khuyên tối ưu hiệu năng và nguồn điện: {synergy_notes}.
"""
        if rk.get('compatible_mainboards_skus'):
            mb_names = [products_by_sku[msku].get('name') for msku in rk['compatible_mainboards_skus'] if msku in products_by_sku]
            doc_text += f"- Bo mạch chủ tương thích gợi ý: {'; '.join(mb_names[:5])}.\n"

        if rk.get('compatible_cpus_skus'):
            cpu_names = [products_by_sku[csku].get('name') for csku in rk['compatible_cpus_skus'] if csku in products_by_sku]
            doc_text += f"- CPU tương thích gợi ý: {'; '.join(cpu_names[:5])}.\n"

        if rk.get('compatible_psus_skus'):
            psu_names = [products_by_sku[psku].get('name') for psku in rk['compatible_psus_skus'] if psku in products_by_sku]
            doc_text += f"- Bộ nguồn PSU tương thích gợi ý: {'; '.join(psu_names[:5])}.\n"

        if rk.get('direct_competitor_skus'):
            comp_names = [products_by_sku[csku].get('name') for csku in rk['direct_competitor_skus'] if csku in products_by_sku]
            doc_text += f"- Sản phẩm đối thủ / thay thế cùng phân khúc: {'; '.join(comp_names[:5])}.\n"

        rag_documents.append({
            "id": f"doc-{sku}",
            "sku": sku,
            "title": name,
            "category": stype,
            "content": doc_text.strip()
        })

        # -------------------------------------------------------------
        # 2. Q&A Dataset Generation (Instruction Fine-Tuning / RAG QA)
        # -------------------------------------------------------------
        # QA 1: Product Specs & Target Audience
        qa_pairs.append({
            "instruction": f"Sản phẩm {name} phù hợp với nhu cầu sử dụng nào và dành cho đối tượng nào?",
            "context": doc_text.strip(),
            "response": f"Sản phẩm {name} (mã SKU {sku}) của {brand} thuộc phân cấp {perf_tier}. Sản phẩm này được thiết kế tối ưu cho nhóm người dùng {target_users}, đáp ứng hoàn hảo các nhu cầu: {primary_use_cases}. {synergy_notes}."
        })

        # QA 2: Compatibility Query
        if stype in ['CPU', 'Mainboard', 'GPU', 'RAM']:
            if stype == 'CPU':
                sck = details.get('socket', '')
                qa_pairs.append({
                    "instruction": f"CPU {name} sử dụng socket gì và tương thích với loại mainboard nào?",
                    "context": doc_text.strip(),
                    "response": f"CPU {name} sử dụng chân cắm {sck}. Để sử dụng CPU này, bạn phải chọn bo mạch chủ sử dụng chân cắm {sck}. {synergy_notes}."
                })
            elif stype == 'Mainboard':
                sck = details.get('socket', '')
                rtype = details.get('memory_type', '')
                qa_pairs.append({
                    "instruction": f"Bo mạch chủ {name} sử dụng socket gì và gắn được RAM chuẩn nào?",
                    "context": doc_text.strip(),
                    "response": f"Bo mạch chủ {name} sử dụng Socket {sck} và hỗ trợ chuẩn RAM {rtype}. Bo mạch này chỉ lắp được CPU dùng Socket {sck} và RAM {rtype}."
                })
            elif stype == 'GPU':
                rec_psu = details.get('recommended_psu', '650W')
                qa_pairs.append({
                    "instruction": f"Card màn hình {name} yêu cầu nguồn máy tính (PSU) bao nhiêu Watt?",
                    "context": doc_text.strip(),
                    "response": f"Card đồ họa {name} yêu cầu bộ nguồn máy tính (PSU) có công suất từ {rec_psu} trở lên để đảm bảo hệ thống vận hành ổn định và an toàn khi tải nặng."
                })

        # -------------------------------------------------------------
        # 3. Knowledge Graph Triplets (Subject - Relation - Object)
        # -------------------------------------------------------------
        graph_triplets.append({"subject": name, "relation": "THUOC_HANG", "object": brand})
        graph_triplets.append({"subject": name, "relation": "THUOC_PHAN_CAP", "object": perf_tier})
        
        for uc_item in uc.get('primary_use_cases', []):
            graph_triplets.append({"subject": name, "relation": "PHU_HOP_NHU_CAU", "object": uc_item})

        for usr_item in uc.get('target_user_segment', []):
            graph_triplets.append({"subject": name, "relation": "DAP_UNG_DANG_NGUOI_DUNG", "object": usr_item})

        if details.get('socket'):
            graph_triplets.append({"subject": name, "relation": "SU_DUNG_SOCKET", "object": details['socket']})

        if details.get('memory_type'):
            graph_triplets.append({"subject": name, "relation": "HO_TRO_CHUAN_RAM", "object": details['memory_type']})

        if rk.get('compatible_mainboards_skus'):
            for msku in rk['compatible_mainboards_skus'][:5]:
                if msku in products_by_sku:
                    graph_triplets.append({"subject": name, "relation": "TUONG_THICH_MAINBOARD", "object": products_by_sku[msku].get('name')})

        if rk.get('compatible_cpus_skus'):
            for csku in rk['compatible_cpus_skus'][:5]:
                if csku in products_by_sku:
                    graph_triplets.append({"subject": name, "relation": "TUONG_THICH_CPU", "object": products_by_sku[csku].get('name')})

        if rk.get('compatible_psus_skus'):
            for psku in rk['compatible_psus_skus'][:5]:
                if psku in products_by_sku:
                    graph_triplets.append({"subject": name, "relation": "KHUYEN_NGHI_NGUON_PSU", "object": products_by_sku[psku].get('name')})

        # -------------------------------------------------------------
        # 4. Markdown Knowledge Cards Generation (.md files)
        # -------------------------------------------------------------
        safe_file_title = re.sub(r'[^\w\-]', '_', sku)
        card_path = os.path.join(cards_dir, f"{stype.lower()}_{safe_file_title}.md")
        
        card_content = f"""---
id: "{sku}"
name: "{name}"
brand: "{brand}"
category: "{stype}"
price: "{price_str}"
performance_tier: "{perf_tier}"
primary_use_cases: {json.dumps(uc.get('primary_use_cases', []), ensure_ascii=False)}
target_users: {json.dumps(uc.get('target_user_segment', []), ensure_ascii=False)}
---

# Thẻ Tri Thức AI: {name}

## 1. Tổng Quan & Định Vị Tri Thức
- **Thương hiệu**: {brand}
- **Phân loại**: {stype} ({cat})
- **Phân cấp hiệu năng**: {perf_tier}
- **Giá tham khảo**: {price_str}
- **Đối tượng phù hợp**: {target_users}
- **Nhu cầu đáp ứng**: {primary_use_cases}

## 2. Thông Số Kỹ Thuật Chi Tiết
```json
{json.dumps(details, ensure_ascii=False, indent=2)}
```

## 3. Khái Niệm Công Nghệ & Khả Năng Đáp Ứng
- **Công nghệ nổi bật**: {key_concepts}
- **Khuyến nghị phối ghép**: {synergy_notes}

## 4. Tương Thích Linh Kiện & Sản Phẩm Liên Kết
"""
        if rk.get('compatible_mainboards_skus'):
            card_content += "\n### Bo Mạch Chủ Tương Thích:\n"
            for msku in rk['compatible_mainboards_skus'][:5]:
                if msku in products_by_sku:
                    card_content += f"- {products_by_sku[msku].get('name')} (SKU: {msku})\n"

        if rk.get('compatible_cpus_skus'):
            card_content += "\n### CPU Tương Thích:\n"
            for csku in rk['compatible_cpus_skus'][:5]:
                if csku in products_by_sku:
                    card_content += f"- {products_by_sku[csku].get('name')} (SKU: {csku})\n"

        if rk.get('compatible_psus_skus'):
            card_content += "\n### Bộ Nguồn Tương Thích Khuyên Dùng:\n"
            for psku in rk['compatible_psus_skus'][:5]:
                if psku in products_by_sku:
                    card_content += f"- {products_by_sku[psku].get('name')} (SKU: {psku})\n"

        with open(card_path, 'w', encoding='utf-8') as f:
            f.write(card_content)

    # Save RAG Passages JSONL
    rag_jsonl_path = os.path.join(out_dir, 'rag_knowledge_corpus.jsonl')
    print(f"Saving RAG Knowledge Corpus to {rag_jsonl_path} ({len(rag_documents)} passages) ...")
    with open(rag_jsonl_path, 'w', encoding='utf-8') as f:
        for doc in rag_documents:
            f.write(json.dumps(doc, ensure_ascii=False) + '\n')

    # Save Q&A Dataset JSONL
    qa_jsonl_path = os.path.join(out_dir, 'ai_qa_dataset.jsonl')
    print(f"Saving AI Q&A Dataset to {qa_jsonl_path} ({len(qa_pairs)} pairs) ...")
    with open(qa_jsonl_path, 'w', encoding='utf-8') as f:
        for qa in qa_pairs:
            f.write(json.dumps(qa, ensure_ascii=False) + '\n')

    # Save Graph Triplets CSV
    triplets_csv_path = os.path.join(out_dir, 'graph_triplets.csv')
    print(f"Saving GraphRAG Triplets to {triplets_csv_path} ({len(graph_triplets)} triplets) ...")
    df_triplets = pd.DataFrame(graph_triplets)
    df_triplets.to_csv(triplets_csv_path, index=False, encoding='utf-8-sig')

    print("\nAI Knowledge Corpus Generation Completed Successfully!")

if __name__ == '__main__':
    main()
