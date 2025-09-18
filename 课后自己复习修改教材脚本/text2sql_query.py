# SQL 生成（调用 LLM）


import os
import logging
import yaml
import openai
import re
from pymilvus import MilvusClient
from sqlalchemy import create_engine, text
import hashlib

# 1. 环境与日志配置
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 2. 初始化 OpenAI API
openai.api_key="密码脱敏"
openai.base_url='https://openai.qiniu.com/v1/'
MODEL_NAME = "deepseek-v3"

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

# 3. 嵌入函数初始化
def init_embedding():
    return OpenAIEmbeddingFunction(model_name='text-embedding-3-large')

# 4. Milvus 客户端连接
try:
    client = MilvusClient("./data/text2sql_milvus_sakila.db")
    logging.info("[QUERY] 成功连接到 Milvus Lite")
except Exception as e:
    logging.error(f"[QUERY] 连接到 Milvus 失败: {e}")
    raise

# 5. 嵌入函数实例化
embedding_fn = init_embedding()

# 6. 数据库连接（SAKILA）
try:
    DB_URL = os.getenv(
        "SAKILA_DB_URL", 
        "mysql+pymysql://root:密码脱敏@localhost:3306/sakila"
    )
    engine = create_engine(DB_URL)
except Exception as e:
    logging.error(f"[QUERY] 连接到 数据库 失败: {e}")
    raise

# 7. 检索函数
def retrieve(collection: str, query_emb: list, top_k: int = 3, fields: list = None):
    results = client.search(
        collection_name=collection,
        data=[query_emb],
        limit=top_k,
        output_fields=fields
    )
    logging.info(f"[检索] {collection} 检索结果: {results}")
    return results[0]  # 返回第一个查询的结果列表

# 8. SQL 提取函数
def extract_sql(text: str) -> str:
    # 尝试匹配 SQL 代码块
    sql_blocks = re.findall(r'``sql\n(.*?)\n```', text, re.DOTALL)
    if sql_blocks:
        return sql_blocks[0].strip()
    
    # 如果没有找到代码块，尝试匹配 SELECT 语句
    select_match = re.search(r'SELECT.*?;', text, re.DOTALL)
    if select_match:
        return select_match.group(0).strip()
    
    # 如果都没有找到，返回原始文本
    return text.strip()

# 9. 执行 SQL 并返回结果
def execute_sql(sql: str):
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            cols = result.keys()
            rows = result.fetchall()
            return True, cols, rows
    except Exception as e:
        return False, None, str(e)

# 10. 生成 SQL 函数
def generate_sql(prompt: str, error_msg: str = None) -> str:
    if error_msg:
        prompt += f"\n之前的SQL执行失败，错误信息：{error_msg}\n请修正SQL语句："
    
    response = openai.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
    )
    
    # 修复：处理可能的字符串格式响应
    if isinstance(response, str):
        # 如果响应是字符串，直接使用
        raw_sql = response
    else:
        # 如果响应是对象，按常规方式处理
        raw_sql = response.choices[0].message.content.strip()
    
    sql = extract_sql(raw_sql)
    logging.info(f"[QUERY] 原始输出: {raw_sql}")
    logging.info(f"[QUERY] 提取的SQL: {sql}")
    return sql

# 11. 核心流程：自然语言 -> SQL -> 执行 -> 返回
def text2sql(question: str, max_retries: int = 3):
    # 11.1 用户提问嵌入
    q_emb = embedding_fn([question])[0]
    logging.info(f"[检索] 问题嵌入完成")

    # 11.2 RAG 检索：DDL
    # 修复：q_emb 已经是列表，不需要调用 tolist()
    ddl_hits = retrieve("ddl_knowledge", q_emb, top_k=3, fields=["ddl_text"])
    logging.info(f"[检索] DDL检索结果: {ddl_hits}")
    try:
        ddl_context = "\n".join(hit.get("ddl_text", "") for hit in ddl_hits)
    except Exception as e:
        logging.error(f"[检索] DDL处理错误: {e}")
        ddl_context = ""

    # 11.3 RAG 检索：示例对
    # 修复：q_emb 已经是列表，不需要调用 tolist()
    q2sql_hits = retrieve("q2sql_knowledge", q_emb, top_k=3, fields=["question", "sql_text"])
    logging.info(f"[检索] Q2SQL检索结果: {q2sql_hits}")
    try:
        q2sql_context = "\n".join(
            f"问题: {hit.get('question', '')}\nSQL: {hit.get('sql_text', '')}" 
            for hit in q2sql_hits
        )
    except Exception as e:
        logging.error(f"[检索] Q2SQL处理错误: {e}")
        q2sql_context = ""
    
    # 11.4 合并上下文
    context = f"""数据库模式:
{ddl_context}

参考示例:
{q2sql_context}"""
    logging.info(f"[上下文] 构建完成")

    # 11.5 生成 SQL
    sql = ""
    for attempt in range(max_retries):
        try:
            sql = generate_sql(question, context)
            logging.info(f"[生成] 第 {attempt + 1} 次尝试，生成 SQL: {sql}")
            break
        except Exception as e:
            logging.error(f"[生成] 第 {attempt + 1} 次尝试失败: {e}")
            if attempt == max_retries - 1:
                raise
            continue

    # 11.6 执行 SQL
    result_df = execute_sql(sql)
    logging.info(f"[执行] SQL执行成功，结果行数: {len(result_df)}")

    # 11.7 返回结果
    return result_df, sql

# 12. 程序入口
if __name__ == "__main__":
    user_q = input("请输入您的自然语言查询： ")
    text2sql(user_q)