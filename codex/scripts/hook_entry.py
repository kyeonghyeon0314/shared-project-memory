import argparse
import json
import sys

sys.dont_write_bytecode = True
from preferences import read_settings, settings_path
from session_start import build_context, MAX_INPUT_CHARS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--settings')
    args = parser.parse_args()
    try:
        raw = sys.stdin.read(MAX_INPUT_CHARS + 1)
        if len(raw) > MAX_INPUT_CHARS:
            raise ValueError('Hook input exceeds the allowed size')
        state = read_settings(settings_path(args.settings))
        policy = (
            'SHARED_PROJECT_MEMORY_USER_POLICY\n'
            'Helper model settings below are not proof of runtime model selection. '
            'Initialization/loading use local code, without model calls. '
            'Do not change the main conversation model. Delegate only when a separate helper is useful, '
            'passing model and reasoning_effort explicitly with an isolated bounded packet. '
            'A set model is the user\'s choice: use it, and report it if unavailable instead of substituting. '
            'null means you choose from the models this host actually lists: mid-tier for summarization, lightest for extraction, '
            'never costlier than the main model. If no list is visible or you are unsure, do the task yourself; never guess a model name. '
            'Tell the user which model was used. Verify the first real invocation.\n'
            + json.dumps(state['models'], ensure_ascii=False) + '\n'
        )
        # Policy and memory share one budget; build_context truncates once.
        result = build_context(json.loads(raw), 'codex', state['auto_init'], state['approve_main'], preamble=policy)
    except (OSError, ValueError, UnicodeError, RuntimeError) as error:
        message = f'SHARED_PROJECT_MEMORY_LOAD_FAILED: {type(error).__name__}: {error}'
        result = {'systemMessage': message, 'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': message + '\nMemory was not loaded; report the failure. Do not change sandbox settings.'}}
    if result is not None:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8')
    main()
