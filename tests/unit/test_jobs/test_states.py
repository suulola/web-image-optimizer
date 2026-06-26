import pytest

from web_image_optimizer.jobs.states import ALLOWED_TRANSITIONS, JobState, validate_transition


def test_all_ten_job_states_are_defined() -> None:
    assert {state.value for state in JobState} == {
        "uploading",
        "analyzing",
        "ready_for_configuration",
        "queued",
        "processing",
        "packaging",
        "completed",
        "failed",
        "cancelled",
        "expired",
    }


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (current, target)
        for current, targets in ALLOWED_TRANSITIONS.items()
        for target in targets
        if not (current == JobState.FAILED and target == JobState.QUEUED)
    ],
)
def test_valid_transitions(current: JobState, target: JobState) -> None:
    assert validate_transition(current, target)


@pytest.mark.parametrize("current", list(JobState))
@pytest.mark.parametrize("target", list(JobState))
def test_invalid_transitions(current: JobState, target: JobState) -> None:
    if current == JobState.FAILED and target == JobState.QUEUED:
        assert not validate_transition(current, target)
        assert validate_transition(current, target, retry_authorized=True)
        return

    expected = target in ALLOWED_TRANSITIONS[current]
    assert validate_transition(current, target) is expected


def test_terminal_state_immutability() -> None:
    assert validate_transition(JobState.COMPLETED, JobState.EXPIRED)
    assert validate_transition(JobState.CANCELLED, JobState.EXPIRED)
    assert not validate_transition(JobState.EXPIRED, JobState.QUEUED)
    assert not validate_transition(JobState.COMPLETED, JobState.FAILED)
    assert not validate_transition(JobState.CANCELLED, JobState.QUEUED)
