# PassionCode.ai organization profile

The `.github` repository of the `passioncode-ai` organization: the public organization profile,
rendered from [`profile/README.md`](profile/README.md), and the defaults every repository without
its own inherits — [`CONTRIBUTING.md`](CONTRIBUTING.md), [`SECURITY.md`](SECURITY.md) and the
[pull request template](.github/pull_request_template.md). Brand assets used by GitHub live in
[`assets/`](assets/).

## Quick start for a new teammate

1. **Install:** nothing to install. Clone it from the organization's Forgejo:
   `git clone ssh://git@127.0.0.1:2222/passioncode-ai/.github.git` (the address on the Mac Studio; your
   PM agent gives you the forge account and the address to use from your machine). **Check:**
   `git -C .github log -1 --oneline` prints one commit. The organization left GitHub on 2026-12-06:
   https://github.com/passioncode-ai answers 404, so no step here needs github.com.
2. **Configure:** no key. Push access to this repository comes with the organization's
   `contributors` team on the Forgejo.
3. **MCP:** none; this repository holds documents, not a product, and serves no MCP.
4. **Develop:** edit `profile/README.md`, `CONTRIBUTING.md` or the templates, then run
   `git diff --check` and `python3 -m unittest discover -s tests` and confirm every link target
   resolves; land through a pull request on the Forgejo, then confirm `git ls-remote origin main`
   names the merge commit. [AGENTS.md](AGENTS.md) holds the rules.

## License

Open source under the [GNU AGPL-3.0](LICENSE). A [commercial license](COMMERCIAL-LICENSE.md) is
available for use that does not meet the AGPL's terms — [passioncode.ai/business](https://passioncode.ai/business/).
