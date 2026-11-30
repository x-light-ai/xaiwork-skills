# xaiwork-skills

The built-in skill source of the XAIWork skills market. Each folder holds one skill.

## Layout

```
xaiwork-skills/
├── categories.json        optional, groups the skills in the market
├── <skill-name>/
│   ├── SKILL.md           required: front matter with name and description, then the instructions
│   └── ...                files the skill uses (scripts, references)
└── ...
```

- Keep a skill folder directly under the repository root, named like the skill's `name`.
- Put `name` and `description` in the front matter of `SKILL.md`, each on one line.
- The market reads the repository itself; there is no index file to maintain.

## categories.json

```json
{
  "categories": [
    { "id": "dev", "name": { "zh-CN": "开发", "en-US": "Development" }, "skills": ["code-review"] }
  ]
}
```

- A skill goes in one category; skills no category lists show under "Other".
- A skill name that matches no skill is ignored; the file is optional and a broken file means no categories.
