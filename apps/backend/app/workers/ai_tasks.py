from loguru import logger


async def process_ai_placeholder(ctx, trace_id: str | None = None) -> dict[str, str | None]:
    logger.bind(trace_id=trace_id or "-").info("processed ai placeholder task")
    return {"status": "ok", "trace_id": trace_id}
