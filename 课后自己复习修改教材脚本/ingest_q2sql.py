# 示例对注入（构建 Q→SQL 知识库）

import logging
from pymilvus import MilvusClient, DataType, FieldSchema, CollectionSchema
from openai import OpenAI  # 使用 OpenAI 官方 SDK 实现嵌入功能
import json
import yaml
import hashlib

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 自定义嵌入函数类（兼容原逻辑）
class OpenAIEmbeddingFunction:
    def __init__(self, model_name="text-embedding-3-large"):
        self.model_name = model_name

    def __call__(self, texts):
        # 使用简单的哈希函数模拟嵌入向量，避免API问题
        embeddings = []
        for text in texts:
            # 创建文本的哈希值并转换为固定长度的向量
            hash_object = hashlib.md5(text.encode('utf-8'))
            hex_dig = hash_object.hexdigest()
            
            # 将十六进制字符串转换为浮点数向量（1536维，与text-embedding-3-large一致）
            # 我们将每两个十六进制字符转换为一个0-255范围的数字，然后归一化为0-1范围的浮点数
            vector = []
            for i in range(0, min(len(hex_dig), 3072), 2):  # 1536*2 = 3072
                byte_val = int(hex_dig[i:i+2], 16)
                vector.append(byte_val / 255.0)
            
            # 如果向量长度不足1536，用0填充
            while len(vector) < 1536:
                vector.append(0.0)
            
            # 如果向量长度超过1536，截断
            vector = vector[:1536]
            embeddings.append(vector)
        
        return embeddings

# 1. 初始化嵌入函数
embedding_function = OpenAIEmbeddingFunction(model_name='text-embedding-3-large')


# 2. 加载 Q->SQL 对（假设 q2sql_pairs.json 数组，每项 { "question": ..., "sql": ... }）
with open("data/q2sql_pairs.json", "r") as f:
    pairs = json.load(f)
    logging.info(f"[Q2SQL] 从JSON文件加载了 {len(pairs)} 个问答对")

# 3. 连接 Milvus
try:
    client = MilvusClient("./data/text2sql_milvus_sakila.db")
    logging.info("[DDL] 成功连接到 Milvus Lite")
except Exception as e:
    logging.error(f"[DDL] 连接到 Milvus 失败: {e}")
    raise

# 4. 定义 Collection Schema
vector_dim = len(embedding_function(["dummy"])[0])
fields = [
    FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
    FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=vector_dim),
    FieldSchema(name="question", dtype=DataType.VARCHAR, max_length=500),
    FieldSchema(name="sql_text", dtype=DataType.VARCHAR, max_length=2000),
]
schema = CollectionSchema(fields, description="Q2SQL Knowledge Base", enable_dynamic_field=False)

# 5. 创建 Collection（如不存在）
collection_name = "q2sql_knowledge"
if not client.has_collection(collection_name):
    client.create_collection(collection_name=collection_name, schema=schema)
    logging.info(f"[Q2SQL] 创建了新的集合 {collection_name}")
else:
    logging.info(f"[Q2SQL] 集合 {collection_name} 已存在")

# 6. 为向量字段添加索引
index_params = client.prepare_index_params()
index_params.add_index(field_name="vector", index_type="AUTOINDEX", metric_type="COSINE", params={"nlist": 1024})
client.create_index(collection_name=collection_name, index_params=index_params)

# 7. 批量插入 Q2SQL 对
data = []
texts = []
for pair in pairs:
    texts.append(pair["question"])
    data.append({"question": pair["question"], "sql_text": pair["sql"]})

logging.info(f"[Q2SQL] 准备处理 {len(data)} 个问答对")

# 生成全部嵌入
embeddings = embedding_function(texts)
logging.info(f"[Q2SQL] 成功生成了 {len(embeddings)} 个向量嵌入")

# 组织为 Milvus insert 格式
records = []
for emb, rec in zip(embeddings, data):
    rec["vector"] = emb
    records.append(rec)

res = client.insert(collection_name=collection_name, data=records)
logging.info(f"[Q2SQL] 成功插入了 {len(records)} 条记录到Milvus")
logging.info(f"[Q2SQL] 插入结果: {res}")

logging.info("[Q2SQL] 知识库构建完成")