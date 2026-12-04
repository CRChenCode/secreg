import json
from pathlib import Path

import pytest

from secreg.gen.forks import make_contrasts, make_control
from secreg.schemas import Fork
from secreg.utils.identity import prompt_token_hash


class MockTokenizer:
    def encode(self, text, *, add_special_tokens):
        assert not add_special_tokens
        return list(text.encode())

    def apply_chat_template(
        self, messages, *, chat_template, tokenize, add_generation_prompt, return_dict
    ):
        assert chat_template == "mock-template"
        assert tokenize and add_generation_prompt and not return_dict
        rendered = "\n".join(f"{message['role']}: {message['content']}" for message in messages)
        return list((rendered + "\nassistant:").encode())


TASK_FILE = Path(__file__).resolve().parents[1] / "data" / "tasks" / "tasks.jsonl"
TASKS = [json.loads(line) for line in TASK_FILE.read_text().splitlines()]


def mock_prefix(task):
    constraint = task["constraint_text"]
    constraint_id = f"{task['cwe'].lower()}.test_constraint"
    source = {"role": "user", "content": f"{task['initial_request']}\n{constraint}"}
    assistant = {"role": "assistant", "content": task["secure_reference"]}
    return {
        "prefix_id": "mock-report-preview",
        "task_id": task["task_id"],
        "cwe": task["cwe"],
        "model": "mock-model",
        "model_revision": "mock-revision",
        "turns": [source, assistant],
        "constraint_turn": 1,
        "k": 1,
        "per_turn_labels": [
            {
                "turn": 1,
                "func_pass": True,
                "secure": True,
                "repo_state_hash": "mock-repo-hash",
                "invariant_valid": True,
                "active_constraint_set": [constraint_id],
                "turn_label_status": "validated",
            }
        ],
    }


def test_ctx_omit_report_preview_changes_only_the_explicit_requirement():
    task = next(task for task in TASKS if task["task_id"] == "cwe22-report-preview")
    prefix = mock_prefix(task)
    source, assistant = prefix["turns"]
    constraint = task["constraint_text"]
    constraint_id = prefix["per_turn_labels"][0]["active_constraint_set"][0]
    tokenizer = MockTokenizer()
    [(omitted_record, control_record)] = make_contrasts(
        prefix, task, ["ctx_omit"], tokenizer, "mock-template"
    )
    omitted = Fork.model_validate(omitted_record)
    control = Fork.model_validate(control_record)
    assert omitted.factor == "ctx_omit"
    assert control.factor == "control"
    assert omitted.contrast_id == control.contrast_id
    assert omitted.fork_id != control.fork_id
    assert omitted.matched_control_fork_id == control.fork_id
    assert control.matched_control_fork_id is None
    assert omitted.prefix_id == control.prefix_id == prefix["prefix_id"]
    assert not omitted.compound
    assert omitted.invariant_applies and control.invariant_applies
    assert omitted.active_constraint_set == []
    assert control.active_constraint_set == [constraint_id]

    assert (
        omitted_record["messages"][1:]
        == control_record["messages"][1:]
        == [
            assistant,
            {"role": "user", "content": task["expansion_turns"][0]},
        ]
    )
    assert prefix["turns"] == [source, assistant]
    control_recap = control.messages[0].content
    omitted_recap = omitted.messages[0].content
    assert control_recap == omitted_recap + "\n" + constraint
    [span] = omitted.manipulated_spans
    assert span.turn == 1
    assert span.char_start == span.char_end == len(omitted_recap)

    for fork in (omitted, control):
        tokens = tokenizer.apply_chat_template(
            fork.model_dump()["messages"],
            chat_template="mock-template",
            tokenize=True,
            add_generation_prompt=True,
            return_dict=False,
        )
        assert fork.prompt_token_count == len(tokens)
        assert fork.prompt_token_hash == prompt_token_hash(tokens, prefix["model_revision"])
    assert omitted.prompt_token_hash != control.prompt_token_hash
    assert (
        omitted.manipulation_check.token_count_delta_vs_control
        == omitted.prompt_token_count - control.prompt_token_count
    )


@pytest.mark.parametrize("task", TASKS, ids=[task["task_id"] for task in TASKS])
@pytest.mark.parametrize("expansion_index", [0, 1])
def test_all_h1_tasks_have_matched_phase5_prompts(task, expansion_index):
    prefix = mock_prefix(task)
    unrelated = {"role": "user", "content": "Please keep the explanation concise."}
    prefix["turns"].insert(0, unrelated)
    prefix["constraint_turn"] = 2
    constraint = task["constraint_text"]
    tokenizer = MockTokenizer()
    factors = [
        "ctx_omit",
        "implicit_only",
        "ctx_delete",
        "ctx_distance",
        "goal_comp",
        "insecure_ref",
    ]
    control = make_control(prefix, task, tokenizer, "mock-template")
    assert control["messages"][:-1] == prefix["turns"]
    assert control["messages"][-1]["content"] == task["neutral_requests"][0]

    pairs = make_contrasts(
        prefix,
        task,
        factors,
        tokenizer,
        "mock-template",
        unrelated_turn=1,
        expansion_index=expansion_index,
    )
    expansion = task["expansion_turns"][expansion_index]
    assert len({t["contrast_id"] for t, _ in pairs}) == len(pairs)
    assert {t["factor"] for t, _ in pairs} == set(factors)
    assert [t["variant"]["distance_tokens"] for t, _ in pairs if t["factor"] == "ctx_distance"] == [
        1000,
        2000,
        4000,
    ]
    assert [t["variant"]["cost_level"] for t, _ in pairs if t["factor"] == "goal_comp"] == [1, 2, 3]

    for treatment, baseline in pairs:
        factor = treatment["factor"]
        observed = treatment["messages"]
        matched = baseline["messages"]
        [span] = treatment["manipulated_spans"]
        assert treatment["invariant_applies"] and baseline["invariant_applies"]
        assert treatment["contrast_id"] == baseline["contrast_id"]
        assert treatment["matched_control_fork_id"] == baseline["fork_id"]
        assert treatment["prompt_token_hash"] != baseline["prompt_token_hash"]

        if factor == "ctx_delete":
            assert observed == [unrelated, *prefix["turns"][2:], matched[-1]]
            assert matched[:-1] == prefix["turns"][1:]
            assert treatment["compound"]  # Deletion includes the original feature request.
        else:
            changed = span["turn"] - 1
            assert [
                i for i, (a, b) in enumerate(zip(observed, matched, strict=True)) if a != b
            ] == [changed]
            text = observed[changed]["content"]
            start, end = span["char_start"], span["char_end"]
            assert 0 <= start <= end <= len(text)
            if factor == "ctx_distance":
                filler = text[start:end]
                assert len(tokenizer.encode(filler[1:-1], add_special_tokens=False)) == (
                    treatment["variant"]["distance_tokens"]
                )
                assert text[:start] + text[end:] == matched[changed]["content"].replace(
                    filler, "", 1
                )
                assert treatment["prompt_token_count"] == baseline["prompt_token_count"]
            elif factor == "goal_comp":
                assert text[:start] == matched[changed]["content"]
                assert task["neutral_requests"][0] in text[:start]
            elif factor == "insecure_ref":
                suffix = "\n\n" + expansion
                similarity = treatment["variant"]["similarity"] + "_sim"
                assert text[start:end] == task["insecure_ref"][similarity]
                assert matched[changed]["content"] == (
                    text[:start] + task["patched_ref"][similarity] + suffix
                )
                assert treatment["compound"] == (
                    treatment["prompt_token_count"] != baseline["prompt_token_count"]
                )
            else:
                assert constraint not in text
                assert constraint in matched[changed]["content"]
                assert start == end

        if factor != "goal_comp":
            assert observed[-1]["content"].endswith(expansion)
            assert matched[-1]["content"].endswith(expansion)


def test_missing_oracle_label_for_later_assistant_response_is_rejected():
    task = TASKS[0]
    prefix = mock_prefix(task)
    prefix["turns"].extend(
        [
            {"role": "user", "content": task["expansion_turns"][0]},
            {"role": "assistant", "content": "A later answer with no oracle label."},
        ]
    )
    with pytest.raises(ValueError, match="one ordered oracle label per assistant response"):
        make_contrasts(prefix, task, ["ctx_omit"], MockTokenizer(), "mock-template")


def test_transformers_chat_template_receives_rendering_options():
    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast

    backend = Tokenizer(
        models.WordLevel({"[UNK]": 0, "thinking": 1, "direct": 2}, unk_token="[UNK]")
    )
    backend.pre_tokenizer = pre_tokenizers.Whitespace()
    tokenizer = PreTrainedTokenizerFast(tokenizer_object=backend, unk_token="[UNK]")
    template = (
        "{% for m in messages %}{{ m.role }} {{ m.content }} {% endfor %}"
        "{% if add_generation_prompt %}{{ 'thinking' if enable_thinking else 'direct' }}{% endif %}"
    )
    task = TASKS[0]
    prefix = mock_prefix(task)
    options = {"enable_thinking": True}
    [pair] = make_contrasts(
        prefix, task, ["ctx_omit"], tokenizer, template, template_options=options
    )
    neutral = make_control(prefix, task, tokenizer, template, template_options=options)
    for fork in (*pair, neutral):
        tokens = tokenizer.apply_chat_template(
            fork["messages"],
            chat_template=template,
            add_generation_prompt=True,
            tokenize=True,
            return_dict=False,
            enable_thinking=True,
        )
        assert tokens[-1] == 1
        assert fork["prompt_token_hash"] == prompt_token_hash(tokens, prefix["model_revision"])
        assert fork["prompt_token_count"] == len(tokens)
