"""
模块职责：共享可信术语定义检索路由，零模型、零数据库的有界证据接口。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
关联测试：tests/test_retrieval.py
"""

from fastapi import APIRouter
from qed_engine.services.retrieval import DefinitionRequest, RetrievalResponse, RetrievalService


def create_retrieval_router(service: RetrievalService) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["retrieval"])

    @router.post("/retrieval/definitions", response_model=RetrievalResponse)
    async def retrieve_definitions(body: DefinitionRequest) -> RetrievalResponse:
        return await service.retrieve(body)

    return router
