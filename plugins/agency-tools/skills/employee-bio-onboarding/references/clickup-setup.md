# ClickUp: building the form, reading a response, posting results

Load this for setup mode, for reading a response through the connector, and for the hand-back step. Every question, type and option comes from `form-spec.json`; never retype them from memory, because `parse_response.py` matches answers to questions by their exact question text.

## Setup mode: build the form once per workspace

Check first, so a second person running setup does not make a duplicate: search the workspace for a list named `list_name` from the spec (`clickup_search` or `clickup_get_workspace_hierarchy`). If it exists, read its forms (`clickup_execute_operator` model `form`, operator `list`) and stop if `form_name` is already there; give the person its link.

1. **List.** `clickup_create_list` named `list_name` in the space the person chose (`default_space` from the spec when they have no preference).
2. **Custom fields on that list.** Call `clickup_get_operators` for `field.create` first to get the body shape, then create one field per spec entry except `task_name`, with `list_id` set and `name` = the spec's `question`:
   - Use `operation_id` `create_field` for every type (the connector refuses the type-specific operation ids).
   - `short_text`, `text`, `email`, `url`, `number`, `date`, `checkbox`, `attachment`: `type` = the spec type and `type_config: {}`.
   - `drop_down`: `type` = `drop_down` and `type_config: {"sorting": "manual", "options": [{"name": ...}, ...]}` with the spec options in order.
   If a type is refused, read the error, try the type name it suggests, and record anything you could not create for the manual steps below.
3. **Form.** `clickup_execute_operator` model `form`, operator `create` (check the body with `clickup_get_operators` for `form.create`). Send:
   - `name` = `form_name`, `type` = form, `parent` = `{id: <list id>, type: "list"}`.
   - `form_settings.list_id` = the same list id and `form_settings.active` = true, so it publishes.
   - `form_settings.display`: `title` = `form_name`, `description` = the spec `intro`, `layout` = standard, `style` = simple, `theme` = light, `hide_branding` = false, `allow_multiple_submits` = false.
   - `form_settings.fields`, in spec order: `{field: "name", display_name: "Full name", required: true}` first, then one entry per custom field: `field` = `cf_<field id>`, `display_name` = the question, `required` from the spec, `placeholder` = the spec `help` (the headshot gets `photo_guidance` instead of `PHOTO_GUIDANCE`).
   - `form_settings.append_all` = true, so every answer is also copied into the task description (`parse_response.py` reads it as a fallback).
   - `form_settings.submission`: `submit_text` = "Submit", `response_content` = the spec `submit_message`.
4. **Read it back** with `form` `get` and compare the question list against the spec. Give the person the form link and say which questions, if any, they must add by hand.

**Manual fallback** (when the form operator is missing or fails, for example with a 404 or 405 from `form.create` or `form.list`): the list and fields from steps 1 and 2 still save most of the work, because the form only has to point at them. Give the person these steps, in this order: open the list, + View, Form, name it `form_name`, add the fields from the spec in order with the same question text and required flags, set the headshot field as a file upload with the photo guidance as its description, turn on "Add all fields to task description", and share the form link.

## Reading a response

1. Find the task: the URL or id the person gave, or the newest open task in the `list_name` list.
2. `clickup_get_task` with `include: ["custom_fields", "attachments", "description"]`. Save the result as-is to `<working folder>/<task id>-task.json` and run `parse_response.py` on that file.
3. **Headshot download.** Take the attachment id from the intake's `headshot` entry (or the task's attachments), call `clickup_download_task_attachment`, and fetch the returned URL immediately and only once (it expires in minutes and may be single-use), for example `python3 -c "import urllib.request,sys; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])" "<url>" bio-onboarding/<slug>/<slug>-headshot-original.<ext>`. If the fetch fails, call the download tool again for a fresh URL. If the network blocks it, ask the person to drop the photo into the chat or the working folder.

## Hand-back (after check_bio.py passes)

Ask once before writing to ClickUp, unless the person already asked for it to be posted. Then, on the response task:
- `clickup_create_task_comment` with the short bio, the full bio and the alt text, and any headshot warnings in one line.
- `clickup_attach_task_file` for `<slug>-headshot.webp`, `<slug>-headshot.jpg` and `<slug>-headshot-400.webp`.
Leave the status alone; the person moves it when the employee approves the bio.
