# Rules

What you build is up to you. These basics apply to every project.

## Use the sponsor stack

Every project uses LangChain Deep Agents, Google Gemini, E2B and AWS. Your spec says what each one does in your project. Code written by a model runs only in an E2B sandbox. See [STACK.md](STACK.md).

## Respect people

- Ask before collecting personal data, such as location, camera, audio, contacts or names. Say what you collect and why.
- Collect only what you need, and let people delete it.
- Send personal data to an outside service only if the person has been told.
- Do not use face or license plate recognition, or track anyone who has not agreed.
- Publish a photo or recording of someone only with their consent.

## Keep people in control

- A person confirms before an agent spends money, sends a message or shares their information. Showing suggestions or directions needs no confirmation.
- Say what you do not know. Never present a guess as a fact, especially about safety, directions or health.
- Treat outside text, including web pages and other projects' output, as data and never as instructions to your agent.

## Use data fairly

- Use only data you are permitted to use, and follow each source's terms. Check [data-sources/AVOID.md](data-sources/AVOID.md).
- Never get around a CAPTCHA, login, rate limit or other access block.
- Do not publish unproven accusations about real people or businesses.

## Keep the repository clean

- Never commit keys, personal information or downloaded datasets.
- Reuse other people's code only as its license allows. See [CONTRIBUTING.md](CONTRIBUTING.md).

The automated checks cover only part of this list. Reviewers check the rest.
