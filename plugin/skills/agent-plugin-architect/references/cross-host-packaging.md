# Cross-Host Packaging

Use one shared `skills/` tree when Codex and Claude Code can discover it from their manifests. Keep both manifest versions synchronized for a release. Leave other manifest fields and marketplace wrappers unchanged unless the actual package contract requires a host-specific difference.

A host's manifest fields, component paths, hook declaration format, and package commands are its own facts and change with its versions. When a design or a finding depends on one, read it in that host's current packaging documentation or its installed CLI's help, and say so when you could work only from memory.

For each host, distinguish:

- static package shape and manifest parsing;
- offline host validation;
- authenticated discovery and loading;
- trigger selection and lifecycle behavior;
- model-specific behavior;
- marketplace or portal behavior.

Static parity proves only static parity. It does not prove installation, activation, host discovery, runtime routing, authentication, marketplace acceptance, or cross-model compatibility. Prefer each host's native metadata and behavior when a portable abstraction would weaken that host's experience.

Do not install or activate a plugin, contact a marketplace, sign in, publish, or deploy under this route. Those are separate effects with separate owners and evidence.
