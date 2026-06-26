from enum import StrEnum


class JobState(StrEnum):
    UPLOADING = "uploading"
    ANALYZING = "analyzing"
    READY_FOR_CONFIGURATION = "ready_for_configuration"
    QUEUED = "queued"
    PROCESSING = "processing"
    PACKAGING = "packaging"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


ALLOWED_TRANSITIONS: dict[JobState, frozenset[JobState]] = {
    JobState.UPLOADING: frozenset({JobState.ANALYZING, JobState.CANCELLED, JobState.FAILED}),
    JobState.ANALYZING: frozenset(
        {JobState.READY_FOR_CONFIGURATION, JobState.FAILED, JobState.CANCELLED}
    ),
    JobState.READY_FOR_CONFIGURATION: frozenset({JobState.QUEUED, JobState.CANCELLED}),
    JobState.QUEUED: frozenset({JobState.PROCESSING, JobState.CANCELLED, JobState.FAILED}),
    JobState.PROCESSING: frozenset({JobState.PACKAGING, JobState.CANCELLED, JobState.FAILED}),
    JobState.PACKAGING: frozenset({JobState.COMPLETED, JobState.FAILED}),
    JobState.COMPLETED: frozenset({JobState.EXPIRED}),
    JobState.FAILED: frozenset({JobState.EXPIRED, JobState.QUEUED}),
    JobState.CANCELLED: frozenset({JobState.EXPIRED}),
    JobState.EXPIRED: frozenset(),
}


def coerce_state(state: JobState | str) -> JobState:
    return state if isinstance(state, JobState) else JobState(state)


def validate_transition(
    current: JobState | str,
    target: JobState | str,
    *,
    retry_authorized: bool = False,
) -> bool:
    current_state = coerce_state(current)
    target_state = coerce_state(target)

    if current_state == JobState.FAILED and target_state == JobState.QUEUED:
        return retry_authorized
    if current_state == JobState.PROCESSING and target_state == JobState.QUEUED:
        return retry_authorized

    return target_state in ALLOWED_TRANSITIONS[current_state]
