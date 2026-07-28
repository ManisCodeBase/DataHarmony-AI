# Cursor Agent Integration for Spec-Kit

This folder contains the Cursor-specific configuration for Spec-Kit commands.

## Usage

The spec-kit commands are available as Cursor Rules in `.cursor/rules/`.

### Available Commands

| Command | Rule File | Description |
|---------|-----------|-------------|
| `/speckit.constitution` | `speckit-constitution.mdc` | View/update project principles |
| `/speckit.specify` | `speckit-specify.mdc` | Create feature specification |
| `/speckit.clarify` | `speckit-clarify.mdc` | Resolve ambiguities |
| `/speckit.plan` | `speckit-plan.mdc` | Create technical plan |
| `/speckit.tasks` | `speckit-tasks.mdc` | Generate task breakdown |
| `/speckit.implement` | `speckit-implement.mdc` | Execute tasks |

## How to Use

1. Open Cursor Chat (Ctrl+L or Cmd+L)
2. Type the command name (e.g., `/speckit.specify`)
3. Follow the prompts

Alternatively, you can just mention the command in your chat message:
- "Run /speckit.specify to create a spec for user authentication"
- "Execute /speckit.implement for feature 002"
