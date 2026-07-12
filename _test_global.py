"""Test: use backend to insert global doc and verify search"""
import paramiko
import requests

host = "47.103.153.130"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, username="root", password="ZHH112125@@@", look_for_keys=False, allow_agent=False)

# Use Python in the backend container to insert directly (proper types)
code = '''
import asyncio, uuid
from app.core.database import async_session_factory
from app.models.db.document import Document
from app.rag.embedder import embed_single

async def main():
    async with async_session_factory() as db:
        # Find admin KB
        from sqlalchemy import select
        from app.models.db.document import KnowledgeBase
        result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.department_id.is_(None)))
        kb = result.scalar()
        if not kb:
            print("No global KB found")
            return
        print(f"KB: {kb.id} name={kb.name}")

        # Insert test document
        doc = Document(
            id=uuid.uuid4(),
            kb_id=kb.id,
            title="AdminGlobalTestDoc",
            file_type="txt",
            file_path="storage/test.txt",
            status="completed",
            chunk_count=1,
            token_count=10,
            extra_meta={},
            department_id=None,
            user_id=kb.user_id,
        )
        db.add(doc)
        await db.flush()
        print(f"Doc: {doc.id}")

        # Generate real embedding and insert chunk
        content = "公司核心战略规划：全面推进数字化转型和AI赋能，提升组织效能"
        embedding = await embed_single(content)
        print(f"Embedding dims: {len(embedding)}")

        # Insert chunk using raw SQL to handle vector type
        vec_str = "[" + ",".join(str(x) for x in embedding) + "]"
        chunk_id = uuid.uuid4()
        await db.execute(
            __import__("sqlalchemy").text(
                "INSERT INTO document_chunks (id, document_id, content, embedding, chunk_index, token_count, created_at) "
                "VALUES (:id, :doc_id, :content, :vec_str::vector, 0, 20, now())"
            ),
            {"id": chunk_id, "doc_id": doc.id, "content": content, "vec_str": vec_str}
        )
        await db.commit()
        print(f"Chunk: {chunk_id}")
        print("SUCCESS")
        return str(doc.id)

doc_id = asyncio.run(main())
print(f"DOC_ID:{doc_id}")
'''

# Write script to server
stdin, stdout, stderr = ssh.exec_command(f"cat > /tmp/test_insert.py << 'PYEOF'\n{code}\nPYEOF")
ssh.exec_command("cat > /tmp/test_insert.py << 'PYEOF'\n" + code + "\nPYEOF")

# Need different approach - write file then execute
sftp = ssh.open_sftp()
with sftp.file("/tmp/test_insert.py", "w") as f:
    f.write(code)
sftp.close()

stdin, stdout, stderr = ssh.exec_command("cd /opt/ai_knowledge_agent/backend && docker exec ai-knowledge-backend python3 /tmp/test_insert.py 2>&1")
# Actually the file is on the host, not in the container
stdin, stdout, stderr = ssh.exec_command("docker cp /tmp/test_insert.py ai-knowledge-backend:/tmp/test_insert.py && docker exec ai-knowledge-backend python3 /tmp/test_insert.py 2>&1")
out = stdout.read().decode(errors='replace')
err = stderr.read().decode(errors='replace')
print(out)
if err:
    # Filter verbose logs
    for line in err.split('\n'):
        if 'Error' in line or 'Traceback' in line or 'SUCCESS' in line or 'DOC_ID' in line or 'KB:' in line or 'Doc:' in line or 'Chunk:' in line or 'Embedding' in line:
            print(f"  {line.strip()}")

# Extract doc_id
doc_id = None
for line in out.split('\n'):
    if 'DOC_ID:' in line:
        doc_id = line.split('DOC_ID:')[1].strip()
        break

ssh.close()

if doc_id and doc_id != "None":
    print(f"\nGlobal doc inserted: {doc_id}")

    # Test search as hao
    BASE = "http://47.103.153.130/api/v1"
    resp = requests.post(f"{BASE}/auth/login", json={"username": "hao", "password": "123456"})
    token = resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    resp = requests.post(f"{BASE}/knowledge/query", headers=headers, json={"query": "数字化转型 战略规划 AI赋能", "top_k": 5})
    qd = resp.json().get("data", {})
    cits = qd.get("citations", [])
    print(f"Search results: {len(cits)} citations")
    for c in cits:
        print(f"  - {c.get('document_title')} (score: {c.get('score', 0):.4f})")

    if any("AdminGlobalTestDoc" in c.get("document_title", "") for c in cits):
        print("\n[OK] Global doc IS searchable - code logic is correct!")
        print("Problem: Admin never uploaded files to their global KB.")
    else:
        print("\n[FAIL] Global doc NOT searchable - there IS a code bug!")
else:
    print("\nFailed to insert test document")
