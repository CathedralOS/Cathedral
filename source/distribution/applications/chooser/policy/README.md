# Chooser decisions

The installed Chooser and linked Windows workspace share these Omega
decisions. The policy takes data and returns decisions without calling
services.

- [Catalogue](catalogue/catalogue.omg) resolves the hidden template/launcher,
  excludes the background and bounds the visible entries. [Metadata](catalogue/metadata.omg)
  recognizes exact roles and executable type. [Name](catalogue/name.omg) names a new user.
- [Resources](catalogue/resource.omg) validates passive titles and artwork.
  [Assets](catalogue/assets.omg) provides stock records for packaging and the
  linked directory. See the [wire format and authority limits](../RESOURCES.md).
- [Interaction](interaction/interaction.omg) dispatches a typed input to
  [pointer hit testing](interaction/pointer.omg) or [keyboard navigation](interaction/keyboard.omg).
  Both share the [geometry](layout.omg) used by the painter.
- [Actions](interaction/actions.omg) turns a selection into a launch, copy,
  settings, management or retry intent. [Task hits](interaction/tasks.omg)
  select an observed task ticket before any close request.
- [Outcomes](outcomes.omg) interprets actual replies, including refusal,
  lost work, launch receipts and stopped-task observations.

[The app session](../app/session/session.omg) owns service sequencing and
persistent UI state. [Its input entrance](../app/session/input.omg) decodes
Matrix events and tracks scoped pointer edges before invoking interaction policy.
[Its action entrance](../app/session/actions.omg) executes the selected intent
through supplied endpoints. A UI selection grants no authority.

The [desktop policy tests](../../../../../tools/omega-user/policy-test/chooser.omg)
exercise page navigation, stale replies, icon decoding and task ticket selection.
