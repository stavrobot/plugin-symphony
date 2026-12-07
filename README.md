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
- `create_ticket`: Create a ticket as a Draft.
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

## Approvals

On a Stavrobot version that supports tool approvals, `start_ticket`, `add_comment` and `ticket_action` need your approval before they run. When the agent makes a call that has no approval, the call does not run and Stavrobot sends you an approval request. You can approve that one call, or allow later calls for 1 hour, for 1 day, or always. You can see and revoke approvals on the `/approvals` page of the web interface.

- `start_ticket` needs approval for every call, because it starts the agent.
- `add_comment` is approved per `ticket_id`. An approval covers one exact value, so `sym-7` and `SYM-7` need separate approvals. Use the id that the ticket tools return.
- `ticket_action` is approved per `action`, so `stop`, `needs_input`, `qa`, `done` and `reopen` each have their own approval. You can allow `stop`, `needs_input` and `done` permanently and still be asked for `qa`, which runs the repository's `.symphony/serve` script, and `reopen`, which can start the agent again.

`create_ticket` always creates a Draft and needs no approval, because the agent runs only after a `start_ticket` call, which does need one. The other tools need no approval.

Older Stavrobot versions ignore this setting and start tickets, post replies and apply actions without asking.
