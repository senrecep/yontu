Practice deploying a simple "hello world" application using the cloud.gov command line interface (CLI).

## Get ready

First, set up your command line interface (CLI) (if you haven't already).

Log in:

  1. Enter **`cf login -a api.fr.cloud.gov --sso`**
  1. It'll say `One Time Code ( Get one at `[`https://login.fr.cloud.gov/passcode`](https://login.fr.cloud.gov/passcode)` )` -- visit this login link in your browser.
  1. If you use a cloud.gov account, you may need to log in using your email address, password, and multi-factor authentication token. (EPA, FDIC, GSA, and NSF: use your agency button.)
  1. After you log in, the page will display your 10-character Temporary Authentication Code.
  1. Copy and paste that 10-character code into the command line (no typing indicators will show), and enter it.

## Target your "sandbox"

If you have a federal email address, when you log in for the first time, cloud.gov will start automatically creating a sandbox space for you. You might need to wait up to 5 minutes before it becomes available.

Here's how to deploy a test app in your sandbox using the CLI.

Enter the following `cf target` command:

```sh
cf target -o <ORG> -s <SPACE>
```

Your `<ORG>` is a Cloud Foundry _organization_ named "sandbox-<agencypart>", where <agencypart> is whatever comes right before `.gov` or `.mil` in your
e-mail address. For example, this may be `sandbox-gsa` or `sandbox-epa`. In most cases, your `<SPACE>` is the part of your email before the `@`, e.g. `firstname.lastname`. To get a list of your available organizations, type `cf orgs`.

For example:

```sh
cf target -o sandbox-gsa -s harry.truman
```
