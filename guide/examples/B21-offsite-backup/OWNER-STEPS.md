# The owner's steps — off-site backup

> *An example, shortened from a real list. [About these files](README.md). The console steps were read from AWS's
> documentation when this was written, and screens change. That is why each step says what you should see.*

**These are the steps only a person can do:** signing in to an account, typing a password on the NAS, saying yes. The
session does the rest. It wrote this list **before the first step was due**, so that nothing has to be worked out while
something is half done, and corrected it whenever a step turned out different on the screen.

**How each step is written:** what it is for · what has to be finished first · the steps, in order · what you should
see · what to tell the session · what not to do. If a screen looks different, **stop and send its title and the names
of its buttons**. Don't guess.

## All your steps, in order

| # | Step | After | Time | Undo |
|---|---|---|---|---|
| 1 | Make the upload account and its key | the scripts are committed | 10 min | Delete the account |
| 2 | Make the watcher's read-only account | the same | 10 min | Delete the account |
| 3 | Install on the NAS, with both jobs switched **off** | 1 | 30 min | Delete the folder and both jobs |
| 4 | Change the store's rule for old versions | — | 5 min | Change it back |
| 5 | Start a test round | 3 and 4 | 1 min | Nothing to undo: it uses a test area |
| 6 | Install the corrected scripts, then do step 5 again | each fix | 2 min | Install the earlier version |
| 7 | Say whether each alert email arrived | 5 | as they come | — |
| 8 | Restore one file | 5 | 5 min, up to 12 hours' wait, 5 min | — |
| 9 | **Approve the switch-over** | the results of 5, 7 and 8, in writing | — | — |
| 10 | Pause the old tool | 9 | 1 min | Resume it |
| 11 | Switch the new job on and start it | 10 | 2 min | Switch it off, resume the old tool |
| 12 | Remove the old tool. **One way** | 30 clean nights, checked by the session | 5 min | ⚠ None |
| 13 | Delete the old tool's account | 30 days after 12 | 2 min | ⚠ None |

**Before all of these, once:** give the session a read-only sign-in to the store. It uses that to check your steps,
and it can't change anything. *(Set up in another project, so its steps aren't here.)* It lasts a few hours; renew it
when the session asks.

**Every `<…>` below is filled in by the session** before it gives you the step, except passwords and keys.

Four of them in full:

## 1 · Make the upload account and its key — about 10 minutes

**What it's for:** the identity the NAS uses to upload. It can add files and mark them deleted. It can't erase old
versions of the backup, restore archived files or change the store's settings.

**Before you start:** open your password manager. Have the permissions file from the repo ready to copy.

1. Sign in to AWS and open **IAM**.
2. **Users → Create user.** Name: `<nas>-upload`. Leave console access **unticked**. **Next.**
3. On **Set permissions**, choose nothing. **Next → Create user.**
4. Open the new user. **Permissions → Add permissions → Create inline policy → JSON.** Replace the text with the
   permissions file. If AWS shows a **security warning or an error**, stop and send its text. **Next.**
5. Name the policy `<nas>-upload-backup`. **Create policy.**
6. **Security credentials → Access keys → Create access key → Other → Next.** Describe it as `backup on the NAS`.
   **Create access key.**
7. Save both values in your password manager **before you choose Done**. AWS shows the secret once.

**What you should see:** one user, one policy, one active key.

**Tell the session:** *"1 done"*. With its read-only sign-in it compares the policy with the repo's file. It never sees
the secret.

**Don't:** add a ready-made policy such as *AmazonS3FullAccess*. Don't paste the secret into a chat, a file in the repo
or an email.

## 3 · Install on the NAS — about 30 minutes, in your own terminal

**What it's for:** everything the backup needs, with both jobs switched off. Nothing runs until step 5.

**Where each part is done:** A and C in a terminal window signed in to the NAS (`ssh <you>@<nas>`), B in a second
window on the machine that holds the repo, D in the NAS's own settings screen. `sudo` asks for your NAS password.

**A · The folder and rclone.** `<build>` is the one for the NAS's processor, and the checksum is the one rclone
publishes:

```
sudo install -d -o root -g root -m 755 <tools-folder>
cd /tmp && curl -fsSLO https://downloads.rclone.org/<version>/rclone-<version>-<build>.zip
echo "<published checksum>  rclone-<version>-<build>.zip" | sha256sum -c -
```

→ It must print `OK`. **If it doesn't, stop.**

```
python3 -c "import zipfile; zipfile.ZipFile('rclone-<version>-<build>.zip').extractall('/tmp/rclone-x')"
sudo install -o root -g root -m 755 /tmp/rclone-x/rclone-<version>-<build>/rclone <tools-folder>/rclone
<tools-folder>/rclone version | head -1
```

→ It must print the version you installed. The checksum library the checker needs takes five more commands. It is
pinned to one file by its checksum, and the last command prints a known test value. The session writes them out.

**B · The scripts.** Run the install command the session prepared. It copies each
file to the NAS and compares it with the repo's.

→ Every line must start with `✓`, and the last must read `All installed and matching.`

**C · The key.** First make the text below in a new note **in your password manager**, with the real values in place
of the capitals, and copy it:

```
[<remote>]
type = s3
provider = AWS
access_key_id = PASTE-THE-KEY-ID
secret_access_key = <paste-the-secret>
region = <region>
no_check_bucket = true
```

Then create a file only root can read:

```
sudo -v
sudo sh -c 'umask 077; cat > <tools-folder>/rclone.conf'
```

⚠ **Run the first line by itself and give your password there.** The second then waits without a word. Only now paste
the text, and press **Enter**, then **Ctrl-D**. Pasted too early, the key would land in the password prompt.

Check it:

```
sudo ls -l <tools-folder>/rclone.conf
sudo <tools-folder>/rclone --config <tools-folder>/rclone.conf lsf --max-depth 1 <remote>:<bucket>/<prefix>/
```

→ The first line must start with `-rw------- 1 root`. The second must list your top-level folders. **Then clear the
terminal window**, so the key isn't left on the screen, and delete the note.

**D · Two jobs in the NAS's scheduler,** both run by **root** and both switched **off**:

| Name | When | Command |
|---|---|---|
| `Media backup` | daily, 02:00 | `/usr/bin/python3 <tools-folder>/backup` |
| `Media backup test` | never by itself; you start it | the test command the session gives you |

**Tell the session:** *"3 done"*. It checks every file's owner, permissions and checksum, and that both jobs are off.

**Don't:** switch either job on. Don't edit the system's own schedule file: the NAS writes it again from its settings,
and your change is lost without a word.

**If anything prints an error:** stop, and send the command and its output, with any line that holds the key removed.

## 8 · Restore one file — 5 minutes, a wait, 5 minutes

**What it's for:** a backup nobody has restored from is a hope. This proves the whole chain once, for a few cents.

1. Sign in to AWS and open **S3**. Open the bucket, then the folder the session names, and tick the file.
2. **Actions → Initiate restore.** Keep the copy for `2` days. Choose **Standard retrieval**: up to about 12 hours.
3. Later, open the file. When it says the restore is complete, choose **Download**.

**Tell the session** where you saved it. It compares the checksum with the NAS's copy.

## 12 · Remove the old tool — about 5 minutes. ⚠ One way

**Before this:** the session shows you the last 30 runs, all `ok`, and a clean comparison.

1. In the old tool, delete its task. ⚠ **Read the confirmation.** If it offers to delete files in the cloud, **cancel
   and say so**. Nothing in the store should be deleted.
2. Unlink its connection to the store, with the same care.
3. Uninstall the package. *(Not in the plan; added on the day. The NAS had started the stopped package again by itself.
   A package that is gone can't be started.)*
4. In AWS, open **IAM → Users →** the old tool's account **→ Security credentials**, and check that its key is still
   inactive.

**Tell the session:** *"old tool removed"*. It confirms that the package is gone. Before step 13 it checks when the key
was last used.
