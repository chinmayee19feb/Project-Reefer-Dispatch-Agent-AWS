"""Phase 2 — chunk every SOP in data/policy and upsert it into Pinecone, incrementally."""
import os, json, time, hashlib
from pathlib import Path
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from langchain_core.documents import Document
from langchain_pinecone import PineconeVectorStore
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
POLICY_DIR = ROOT / "data" / "policy"
MANIFEST = ROOT / "cache" / "sop_manifest.json"

# ---- 1. one embedder, one index per embedder: dimensions never mix ----
if os.getenv("EMBEDDING_MODEL", "local").lower() == "openai":
    from langchain_openai import OpenAIEmbeddings
    embedder, index_name, dim = OpenAIEmbeddings(model="text-embedding-3-small"), "sop-openai-small-1536", 1536
else:
    from langchain_huggingface import HuggingFaceEmbeddings
    local_model = os.getenv("LOCAL_EMBEDDING_MODEL", "BAAI/bge-m3")
    embedder, index_name, dim = HuggingFaceEmbeddings(model_name=local_model, model_kwargs={"device": "cpu"}), "sop-bge-m3-1024", 1024

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
if index_name in pc.list_indexes().names() and pc.describe_index(index_name).dimension != dim:
    pc.delete_index(index_name)              # self-heal: an index with the wrong width is useless
    while index_name in pc.list_indexes().names():
        time.sleep(2)                        # deletion is asynchronous; wait before recreating
if index_name not in pc.list_indexes().names():
    pc.create_index(name=index_name, dimension=dim, metric="cosine",
                    spec=ServerlessSpec(cloud="aws", region="us-east-1"))
index = pc.Index(index_name)
store = PineconeVectorStore(index_name=index_name, embedding=embedder)

# ---- 2. one parser, any format ----
splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=60)

def chunk_file(path: Path) -> list[Document]:
    ext = path.suffix.lower()
    if ext == ".md":                          # split on headings first so a chunk never straddles two sections
        by_heading = MarkdownHeaderTextSplitter([("#", "h1"), ("##", "h2"), ("###", "h3")], strip_headers=False)
        sections = by_heading.split_text(path.read_text(encoding="utf-8"))   # heading text stays in the chunk
        docs = splitter.split_documents(sections)
    elif ext == ".txt":
        docs = splitter.split_documents([Document(page_content=path.read_text(encoding="utf-8"))])
    elif ext == ".pdf":
        import pypdf
        pages = [Document(page_content=p.extract_text() or "", metadata={"page": n + 1})
                 for n, p in enumerate(pypdf.PdfReader(str(path)).pages)]
        docs = splitter.split_documents(pages)
    elif ext in (".csv", ".xlsx"):            # one row = one chunk: "col: value | col: value"
        import pandas as pd
        table = pd.read_csv(path) if ext == ".csv" else pd.read_excel(path)
        docs = [Document(page_content=" | ".join(f"{c}: {v}" for c, v in row.items() if pd.notna(v)),
                         metadata={"row": int(n)}) for n, row in table.iterrows()]
    else:
        return []
    return [d for d in docs if d.page_content.strip()]

def purge(file_name: str) -> None:
    """Delete every vector whose ID starts with '<file>-' (works on every index type)."""
    for page in index.list(prefix=f"{file_name}-"):
        index.delete(ids=list(page))

# ---- 3. incremental sync keyed on a content hash ----
PATTERNS = ("*.md", "*.pdf", "*.txt", "*.csv", "*.xlsx")

def policy_files() -> dict[str, Path]:
    return {p.name: p for pat in PATTERNS for p in sorted(POLICY_DIR.glob(pat))}

def sync(name: str, path: Path) -> int:
    """Replace this file's vectors with freshly chunked ones. Returns the chunk count."""
    purge(name)                              # replace, never duplicate
    chunks = chunk_file(path)
    for n, chunk in enumerate(chunks):
        chunk.metadata.update(source_file=name, file_format=path.suffix[1:].upper(), chunk=n)
    for start in range(0, len(chunks), 100): # batches keep each request small
        batch = chunks[start:start + 100]
        store.add_documents(batch, ids=[f"{name}-{n}" for n in range(start, start + len(batch))])
    return len(chunks)

if __name__ == "__main__":
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    files = policy_files()
    for gone in sorted(set(manifest) - set(files)):      # deleted on disk -> deleted in the index
        purge(gone); manifest.pop(gone); print(f"purged     {gone}")
    for name, path in files.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if manifest.get(name, {}).get("sha256") == digest:
            print(f"unchanged  {name}"); continue
        count = sync(name, path)
        manifest[name] = {"sha256": digest, "chunks": count}
        print(f"synced     {name}: {count} chunks")
    MANIFEST.parent.mkdir(exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2))
