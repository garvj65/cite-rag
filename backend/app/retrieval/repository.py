"""Exact vector search and indexed English full-text search in PostgreSQL."""

from collections.abc import Sequence

from sqlalchemy import ColumnElement, Engine, Text, case, cast, exists, func, select
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session

from app.db.models import Chunk, Document
from app.retrieval.models import SearchHit


def _any_word_query(query: str) -> ColumnElement[str]:
    """Match passages holding any word of the text; quoting keeps it data, never operators."""
    words = func.unnest(func.tsvector_to_array(func.to_tsvector("english", query))).column_valued(
        "word"
    )
    joined = select(func.string_agg(func.quote_literal(words), " | ")).scalar_subquery()
    return cast(cast(joined, Text), TSQUERY)


def _hit(
    chunk: Chunk, document: Document, score: float, keyword_score: float | None = None
) -> SearchHit:
    return SearchHit(
        chunk_id=chunk.id,
        doc_id=chunk.doc_id,
        document_title=document.title,
        source=document.source,
        source_url=document.source_url,
        page=chunk.page_number,
        chunk_index=chunk.chunk_index,
        text=chunk.text,
        score=score,
        keyword_score=keyword_score,
    )


class PostgresSearchRepository:
    """Read profile-scoped passages without calling an embedding or chat provider."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def has_profile(self, profile: str) -> bool:
        """Check for indexed passages before spending provider quota on a question."""
        with Session(self._engine) as session:
            return bool(session.scalar(select(exists().where(Chunk.profile == profile))))

    def vector_search(self, profile: str, vector: Sequence[float], k: int) -> list[SearchHit]:
        """Return exact cosine neighbors; no approximate index changes baseline recall."""
        distance = Chunk.embedding.cosine_distance(list(vector))
        statement = (
            select(Chunk, Document, (1 - distance).label("score"))
            .join(Document, Document.id == Chunk.doc_id)
            .where(Chunk.profile == profile)
            .order_by(distance, Chunk.doc_id, Chunk.page_number, Chunk.chunk_index, Chunk.id)
            .limit(k)
        )
        with Session(self._engine) as session:
            return [
                _hit(chunk, document, float(score))
                for chunk, document, score in session.execute(statement)
            ]

    def keyword_search(self, profile: str, query: str, k: int) -> list[SearchHit]:
        """Rank passages by how many of the words they hold, and how often.

        The rank only orders passages. `keyword_score` is the evidence for answering and stays
        zero unless one passage holds every word, so ranking more passages never loosens the
        answer gate.
        """
        any_word = _any_word_query(query)
        every_word = func.websearch_to_tsquery("english", query)
        rank = func.ts_rank(Chunk.search_vector, any_word)
        evidence = case(
            (
                Chunk.search_vector.bool_op("@@")(every_word),
                func.ts_rank_cd(Chunk.search_vector, every_word),
            ),
            else_=0.0,
        )
        statement = (
            select(Chunk, Document, rank.label("rank"), evidence.label("evidence"))
            .join(Document, Document.id == Chunk.doc_id)
            .where(Chunk.profile == profile, Chunk.search_vector.bool_op("@@")(any_word))
            .order_by(rank.desc(), Chunk.doc_id, Chunk.page_number, Chunk.chunk_index, Chunk.id)
            .limit(k)
        )
        with Session(self._engine) as session:
            return [
                _hit(chunk, document, float(score), float(strength))
                for chunk, document, score, strength in session.execute(statement)
            ]
