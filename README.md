# plugin-symphony

Create and manage coding-agent tickets on a Symphony tracker, and follow the agent's replies until the work is done.

## Prerequisites

A running Symphony instance with `webui.api_token` set in its `config.yaml`, reachable from Stavrobot.

## Install

Tell Stavrobot to install https://github.com/stavrobot/plugin-symphony

## Configuration

- `base_url`: the web UI address of your Symphony instance, such as `https://symphony.example.com`, without `/api/v1`.
- `api_token`: the instance's `webui.api_token` value from `config.yaml`. This secret can create, edit and start tickets.

## Tools

- `get_guide`: Fetch the agent API guide, the authoritative reference for endpoints, fields and errors.
- `list_tickets`: List ticket summaries, optionally filtered by state or updated time.
- `get_ticket`: Get one ticket with polling helpers for new comments and turn readiness.
- `create_ticket`: Create a ticket as a Draft or start it immediately.
- `edit_ticket`: Change or clear a Draft ticket's title, description, repo_url or model.
- `delete_ticket`: Delete a Draft ticket, its text and its uploaded files.
- `start_ticket`: Start a Draft ticket and hand it to the agent.
- `ticket_action`: Apply a state action: stop, needs_input, qa, done or reopen.
- `add_comment`: Post a reply to a ticket that is waiting for input.
- `list_models`: List the configured model aliases.
- `list_projects`: List the projects managed on the instance.
- `add_project`: Add a project to the managed list.
- `rename_project`: Rename a managed project's display label.
- `remove_project`: Remove a project from the managed list.
- `upload_file`: Attach a file to a Draft ticket's description.
- `download_file`: Download a file attached to a ticket or one of its comments.
