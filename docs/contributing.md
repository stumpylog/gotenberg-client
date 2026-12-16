# Contributing

This document outlines how to contribute to the gotenberg-client project effectively.

## Questions and Support

For general questions and support, please use our
[Q&A Discussions](https://github.com/stumpylog/gotenberg-client/discussions/categories/q-a)
forum.

## Feature Requests

We use the
[Ideas category in Github Discussions](https://github.com/stumpylog/gotenberg-client/discussions/categories/ideas)
for feature requests and project improvements. Please check existing discussions before
creating a new one to avoid duplicates.

## Bug Reports

If you've identified a bug:

1. Check existing issues to avoid duplicates
2. Create a new issue using the bug report template
3. Include:
    - Python version
    - gotenberg-client version
    - Gotenberg server version
    - Minimal code example demonstrating the bug
    - Expected vs actual behavior
    - Error messages/stack traces if applicable

## Development Setup

1. Fork and clone the repository
1. Install [`uv`](https://astral.sh/uv/), which installs the tools and the project environments
    ```bash
    curl -LsSf https://astral.sh/uv/install.sh | sh
    ```
1. Install [`hatch`](https://github.com/pypa/hatch), which manages every environment the project uses
    ```bash
    uv tool install hatch
    ```
1. Install the Git hooks. They run with [`prek`](https://github.com/j178/prek), which hatch installs into its own environment
    ```bash
    hatch run prek:install
    ```

## Code Style

Everything runs through [`hatch`](https://github.com/pypa/hatch):

- Run tests: `hatch test`
- Run tests without the Docker stack: `hatch test -m "not live"`
- Format & lint code: `hatch fmt`
- Check formatting: `hatch fmt --check`
- Check typing: `hatch run typing:run`
- Run every Git hook on all files: `hatch run prek:check`
- Update the hook versions: `hatch run prek:update`
- Build documentation: `hatch run docs:build`, or preview it with `hatch run docs:serve`

The live tests start Gotenberg and an nginx web server with Docker, so they need Docker running locally.

Please ensure all tests pass and code is properly formatted before submitting changes.
The code must pass the CI to be merged.

## Pull Request Process

1. Create a new branch from `develop`
2. Make your changes
3. Update tests and documentation
4. Run the test suite
5. Submit a PR against `develop`
6. Reference any related issues

PRs should:

- Focus on a single feature/fix
- Include tests for new functionality
- Update documentation as needed
- Follow existing code style

## License

By contributing, you agree that your contributions will be licensed under the same terms
as the project.
