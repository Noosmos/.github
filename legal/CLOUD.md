# Cloud and data

Version 2026-12-13. Part of the [Terms of Service](TERMS.md). Personal data is handled as the
[Privacy Policy](PRIVACY.md) says.

## Local first

The PassionCode.ai apps run on your machines and do not send your work to us, unless your organization gives a
[Training Opt-in](#training-opt-in), and then only the records within its scope. Your model keys stay on the machine
that holds them, and outside a Training Opt-in so do your code, your projects and your agents' conversations. Models
are called by each machine's own agents with your own subscriptions and keys. Without a PassionCode.ai account
nothing reaches our servers except the anonymous usage counts each app describes and lets you switch off.

## What syncs when you connect

| Connected feature | What reaches our servers | What never does |
|---|---|---|
| An organization workspace | members, roles, the shared board (tasks, their notes, who holds what), the workspace's settings, and the spend and usage records your agents report | your source code, your files, model keys, the content of your agents' conversations |
| PassionCode Cloud | what you choose to host there: the workspace, its memory, the agents you run in the cloud and their data | anything you keep on your own machines |
| An internal design review or a review by an independent model | the artefact you send for a call (an agent definition, a design, a diff, a decision) and the answer | anything you did not send |
| Billing | the organization's billing details and invoices | card numbers, which stay with the payment provider |

Data moves encrypted in transit. Machines of one organization reach each other through the organization's own relay,
under the access levels its administrator sets.

## Where it is kept

PassionCode Cloud runs in the European Union (Frankfurt, Germany) unless your order names another region, on
infrastructure providers bound by data processing terms. The current list of sub-processors is in the
[Privacy Policy](PRIVACY.md#who-processes-it-for-us). An Enterprise organization may run its cloud in its own
account.

## Who owns what

- **Yours:** your code, data and documents; your organization's brain (its data room, project and process knowledge,
  lessons from your own work); the templates and agents you modify; everything your agents produce. You may export
  them at any time.
- **Ours:** the brains we bring (the knowledge base of agents, the templates and presets as we ship them, the engine,
  the access model between brains, the learning across organizations), the service and our trademarks. A delivered
  build reaches you under the [Client license](CLIENT-LICENSE.md).

For your organization's data in the cloud you are the controller and PassionCode.ai processes it on your instructions
under a data processing agreement, available on request at commercial@passioncode.ai.

## How the brains are protected

A customer reaches only the part of our brains we share with customers, through metered doors: every call carries the
customer's own artefact, the answer is about that artefact, each call and each month are limited, each call is logged,
and systematic extraction breaks the [Terms](TERMS.md#4-using-the-service-fairly). The parts that are never shared
stay on our servers and are never published.

## Learning across organizations

By default your work stays on your machines or your own cloud and trains nothing. Only with your paid, scoped and revocable opt-in do scrubbed records train the shared models, each with its provenance record; raw records are never passed on.

That opt-in is the [Training Opt-in](#training-opt-in). Technical lessons from your use (how an agent fails, which
fix held, which pattern works) enter our knowledge base only under it, in anonymised form, stripped of your data,
names, content and anything that identifies you, and reviewed first. Your data is never shown to another customer,
and saying no changes nothing in your plan or service.

## Training Opt-in

A "Training Opt-in" is a separate agreement in which an organization lets PassionCode.ai use records of its work to
train or fine-tune the shared models and to draw technical lessons for our knowledge base. Without one, nothing of yours trains or fine-tunes a model. It is off by default: no plan
includes it, no setting or box is turned on or ticked in advance, and saying no changes nothing in your plan or
service. Someone who can act for your organization signs it.

- **Scope.** It names the data sets or classes of records it covers and the uses it allows. Nothing outside that scope
  is used, and you may narrow the scope at any time.
- **Paid.** Your organization receives in return what the agreement states, such as a payment, a credit or a lower
  price.
- **Scrubbed.** Before a record is used, secrets, keys, names and other personal data are removed or anonymised. Raw
  records are never passed on to anyone or shown to another customer.
- **Recorded.** We keep each Training Opt-in with its scope, date, terms and signer. Each record used carries a
  provenance record: the agreement, the scope, the scrub method and the date.
- **Revocable.** You may revoke it at any time, in whole or in part, by writing to commercial@passioncode.ai. From the
  day we receive your notice, no record it covered is used for further training, and the copies we kept for training
  are deleted within 30 days. A model trained before then is not retrained or deleted: it keeps what it learned from
  the scrubbed records.
- **Personal data.** Personal data is used under a Training Opt-in only on a valid legal basis under data protection
  law, which the agreement names, and special categories of personal data (GDPR Art. 9) are left out.

## Cancellation and deletion

You can export your cloud data at any time. After a plan ends, the cloud data stays exportable for 30 days and is then
deleted, together with its backups within a further 30 days, except what the law requires us to keep (invoices).
Lessons merged into our knowledge base under a Training Opt-in stay in their anonymised form, as the
[Training Opt-in](#training-opt-in) says for a model trained before a revocation.
Data on your own machines is never touched.
