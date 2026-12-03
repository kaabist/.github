<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
  <img alt="Kaabist: web automation that keeps working when sites change" src="assets/banner-light.svg" width="100%">
</picture>

<p align="center">
  <a href="https://kaab.ist"><b>Website</b></a> &nbsp;·&nbsp;
  <a href="https://docs.kaab.ist"><b>Docs</b></a> &nbsp;·&nbsp;
  <a href="https://docs.kaab.ist/getting-started/first-job"><b>Your first job</b></a> &nbsp;·&nbsp;
  <a href="https://kaab.ist/pricing"><b>Pricing</b></a> &nbsp;·&nbsp;
  <a href="https://app.kaab.ist"><b>Panel</b></a>
</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@kaabist/sdk"><img alt="npm" src="https://img.shields.io/npm/v/@kaabist/sdk?style=flat-square&label=%40kaabist%2Fsdk&color=2563eb"></a>
  <a href="https://pypi.org/project/kaabist/"><img alt="PyPI" src="https://img.shields.io/pypi/v/kaabist?style=flat-square&label=pypi%20kaabist&color=2563eb"></a>
  <a href="https://pkg.go.dev/github.com/kaabist/kaab-go"><img alt="Go" src="https://img.shields.io/github/v/tag/kaabist/kaab-go?style=flat-square&label=kaab-go&color=2563eb"></a>
  <a href="https://www.npmjs.com/package/@kaabist/n8n-nodes-kaabist"><img alt="n8n" src="https://img.shields.io/npm/v/@kaabist/n8n-nodes-kaabist?style=flat-square&label=n8n%20node&color=2563eb"></a>
</p>

Kaabist runs web automation as an API. You describe a task once as a versioned **program** (open
a page, sign in, click, read typed data) and run it as a **job** from any language. When the site
changes under it, the job finds the moved element, finishes, and files a fix for you to approve.

- **Self-healing locators.** A selector that stops matching is relocated with a confidence score;
  the job finishes and a proposal keeps the fix.
- **Typed results.** Money, dates, numbers, booleans, URLs and lists come back parsed and checked
  against the program's schema.
- **Human in the loop.** A job that needs a one-time code or a decision parks and waits for an
  answer, then carries on.
- **Safe side effects.** Steps that submit forms or place orders are fenced, so a retry never does
  them twice.
- **HTTP or browser.** Each job takes the cheapest tier that works and moves to a real browser only
  when it has to.

## Try it on a real site

[books.toscrape.com](https://books.toscrape.com) is a sandbox shop made for scraping practice.
This schema reads every book on its first page: the title, the price as a number with its
currency, whether it is in stock, and the link to the book. It is also in this repository as
[`examples/books.schema.json`](https://github.com/kaabist/.github/blob/main/examples/books.schema.json).

```json
{
  "books": {
    "selector": "article.product_pod",
    "many": true,
    "min_items": 1,
    "fields": {
      "title": { "selector": "h3 a", "attr": "title" },
      "price": { "selector": ".price_color", "type": "money", "locale": "en", "currency": "GBP" },
      "in_stock": { "selector": ".instock.availability", "type": "boolean" },
      "url": { "selector": "h3 a", "attr": "href", "type": "url" }
    }
  }
}
```

Create a test key under **Settings → API keys** in the [panel](https://app.kaab.ist), then run it
from whichever you prefer.

<details open>
<summary><b>CLI</b></summary>

```bash
go install github.com/kaabist/kaab-go/cmd/kaab@latest
kaab auth login   # paste your sk_test_ key

curl -sO https://raw.githubusercontent.com/kaabist/.github/main/examples/books.schema.json
kaab jobs run --url https://books.toscrape.com --extract @books.schema.json --wait 30 | jq '.books[0]'
```

```text
job_01m8xxwvs9svwqxajqsf5qsnwj succeeded in 1.1 s · http · 1 credit
{
  "in_stock": true,
  "price": {
    "amount": 51.77,
    "currency": "GBP"
  },
  "title": "A Light in the Attic",
  "url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
}
```

</details>

<details>
<summary><b>TypeScript</b></summary>

```bash
npm install @kaabist/sdk
export KAAB_API_KEY=sk_test_…
```

```ts
import { Kaab } from "@kaabist/sdk";

const kaab = new Kaab(); // reads KAAB_API_KEY

const job = await kaab.jobs.create({
  url: "https://books.toscrape.com",
  extract: {
    books: {
      selector: "article.product_pod",
      many: true,
      min_items: 1,
      fields: {
        title: { selector: "h3 a", attr: "title" },
        price: { selector: ".price_color", type: "money", locale: "en", currency: "GBP" },
        in_stock: { selector: ".instock.availability", type: "boolean" },
        url: { selector: "h3 a", attr: "href", type: "url" },
      },
    },
  },
  wait: 30,
});

console.log(job.status, job.data); // succeeded { books: [ { title: "A Light in the Attic", … }, … ] }
```

</details>

<details>
<summary><b>Python</b></summary>

```bash
pip install kaabist
export KAAB_API_KEY=sk_test_…
```

```python
import json
from kaabist import Kaab

kaab = Kaab()  # reads KAAB_API_KEY

with open("books.schema.json") as f:
    schema = json.load(f)

job = kaab.jobs.create(url="https://books.toscrape.com", extract=schema, wait=30)
print(job.status, len(job.data.to_dict()["books"]))  # succeeded 20
```

</details>

<details>
<summary><b>curl</b></summary>

```bash
curl -s https://api.kaab.ist/v1/jobs \
  -H "Authorization: Bearer $KAAB_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Prefer: wait=30" \
  -d "{\"url\": \"https://books.toscrape.com\", \"extract\": $(cat books.schema.json)}" \
  | jq '.status, (.data.books | length)'
```

</details>

## When the site changes

A program keeps its selectors, and sites move things. When a selector stops matching, the job
does not fail: it scores the page's candidates by their structure, the shape of the value they
hold and how unique they are. At 0.90 or above it uses the best one, finishes, and tells you with
a `healed_locator_used` warning; below that the job parks for you to decide. Either way the new
locator waits in a proposal, and nothing changes the program until you approve it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/heal-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/heal-light.svg">
  <img alt="A redesigned page moves the price. The job scores candidates, finds the price with confidence 0.94, finishes and files a proposal" src="assets/heal-light.svg" width="100%">
</picture>

## The life of a job

```mermaid
flowchart LR
  A[POST /v1/jobs] --> B{HTTP tier<br/>enough?}
  B -- yes --> C[Extract]
  B -- no --> D[Browser tier] --> C
  C --> E{Selector<br/>matches?}
  E -- yes --> F[succeeded]
  E -- no --> G[Heal] --> F
  G -. proposal .-> H[You approve<br/>new version]
  C --> I{Needs a code<br/>or a decision?}
  I -- yes --> J[awaiting_input /<br/>needs_attention] -- answer --> C
```

A job ends in one envelope: `status`, the typed `data`, the `warnings` you should know about and
`meta` with the tier, the steps and the credits it cost.

## A login that asks for a code

Programs can sign in. A secret input is encrypted and never returned; a one-time code is asked of
a person while the job waits, and the session is saved so the next run skips the login.

```ts
const job = await kaab.jobs.create({
  program: "portal-invoices@production",
  inputs: { email: process.env.LOGIN_EMAIL ?? "", password: process.env.LOGIN_PASSWORD ?? "" },
});

const done = await kaab.jobs.wait(job.id, {
  timeoutMs: 300_000,
  onInput: async (request) => askForCode(request.prompt ?? request.name), // Slack, SMS, a prompt…
});
console.log(done.status, done.data);
```

The person can also answer on a [hosted page](https://docs.kaab.ist/guides/hosted-resolve) that
needs no account, or from the [n8n node](https://github.com/kaabist/n8n-nodes-kaabist) through
Telegram or Slack.

## On a schedule

Run a program on a cron and hear only when a field you care about changes:

```ts
await kaab.schedules.create({
  program: "shop-prices@latest", // follows the alias: publishing a fix changes what runs
  cron: "0 * * * *",
  timezone: "Europe/Istanbul",
  change_detection: { enabled: true, fields: ["price"] },
  overlap_policy: "skip",
});
```

Results arrive as signed [webhooks](https://docs.kaab.ist/guides/webhooks), with the same
envelope as a job you started yourself.

## Clients and integrations

| | Install | |
|---|---|---|
| **TypeScript** | `npm install @kaabist/sdk` | [guide](https://docs.kaab.ist/guides/sdks) |
| **Python** | `pip install kaabist` | [guide](https://docs.kaab.ist/guides/sdks) |
| **Go** | `go get github.com/kaabist/kaab-go` | [kaab-go](https://github.com/kaabist/kaab-go) |
| **CLI** | `go install github.com/kaabist/kaab-go/cmd/kaab@latest` | [guide](https://docs.kaab.ist/guides/cli) |
| **n8n** | Community node `@kaabist/n8n-nodes-kaabist` | [n8n-nodes-kaabist](https://github.com/kaabist/n8n-nodes-kaabist) |
| **MCP** | Connect a coding agent to Kaabist | [guide](https://docs.kaab.ist/guides/mcp) |

## Learn more

- [What Kaabist is](https://docs.kaab.ist/getting-started): programs, jobs, tiers, parking and
  healing on one page
- [Lists and pagination](https://docs.kaab.ist/guides/lists-and-pagination): every page of a
  catalogue, with bounds a job cannot walk past
- [Authenticated flows](https://docs.kaab.ist/guides/authenticated-flows): sign-ins, one-time codes
  and saved sessions
- [Side-effect safety](https://docs.kaab.ist/guides/side-effect-safety): forms and orders that are
  never sent twice
- [Testing](https://docs.kaab.ist/guides/testing): test keys, cost estimates and replaying a
  version against a stored page

<p align="center"><sub>Questions, bugs or ideas: open an issue in the repository it is about, or write through <a href="https://kaab.ist">kaab.ist</a>.</sub></p>
