from fastapi import APIRouter

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge"])


@router.get("/{kb_id}")
def get_knowledge_base(kb_id: str):
    return {"id": kb_id}
