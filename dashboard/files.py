"""Confined read-only access to workspace files."""
import fnmatch
import os
import re
import stat
from pathlib import Path, PurePosixPath

MAX_BYTES = 1048576
PATTERNS = (Path(__file__).resolve().parent.parent/'config/exclude.txt').read_text().splitlines()


class InvalidPath(ValueError):
    pass


class Unavailable(Exception):
    pass


# Directory patterns match whole names or names with known backup tails removed.
DIRECTORY_PATTERNS = {p.removeprefix('**/').removesuffix('/**').casefold()
                      for p in PATTERNS if p.endswith('/**')}


def excluded(path):
    for part in PurePosixPath(path).parts:
        name = part.casefold()
        names = {name}
        if name.startswith('#') and name.endswith('#'):
            names.add(name[1:-1])
        # Common file-manager and manual copy names, including before extensions.
        names.add(re.sub(r'^(?:copy of |old[-_ ]|backup[-_ ])', '', name))
        names.add(re.sub(r' (?:- )?copy(?=\.[^.]+$)| \(\d+\)(?=\.[^.]+$)', '', name))
        candidates = set(names)
        for item in names:
            for index, char in enumerate(item):
                if index and char in '.-_~# ,(':
                    tail = item[index:]
                    # Source, documentation and example names are not backups.
                    if re.fullmatch(r'(?:\.example|\.md|-guide\.md|_test\.py)', tail):
                        continue
                    candidates.add(item[:index])
                    if item.startswith('.'):
                        candidates.add(item[1:index])
        directory_name = name
        while True:
            stripped = re.sub(r'(?:~|\.(?:bak|old|orig|backup|swp|save|tmp|[0-9]+))$', '', directory_name)
            if stripped == directory_name:
                break
            directory_name = stripped
        for pattern in PATTERNS:
            pattern = pattern.removeprefix('**/').removesuffix('/**').casefold()
            if not pattern:
                continue
            if pattern in DIRECTORY_PATTERNS:
                if fnmatch.fnmatchcase(name, pattern) or fnmatch.fnmatchcase(directory_name, pattern): return True
            elif any(fnmatch.fnmatchcase(candidate, pattern) for candidate in candidates):
                return True
    return False


def allowed_root(root, roots):
    try:
        actual=os.path.realpath(root,strict=True)
    except (OSError,ValueError):
        return False
    for base in roots:
        try:
            base_path=os.path.abspath(base)
            canonical_base=os.path.realpath(base_path,strict=True)
            # A configured boundary must never be redirected by a symlink.
            if canonical_base != base_path:
                continue
            if actual != canonical_base and os.path.commonpath((actual,canonical_base)) == canonical_base:
                return True
        except (OSError,ValueError):
            continue
    return False


def safe_open(root, relative, directory=False, allowed_roots=None):
    if not isinstance(relative,str) or '\0' in relative or len(relative.encode('utf-8')) > 4096 or relative.startswith('/') or '..' in PurePosixPath(relative).parts:
        raise InvalidPath()
    if excluded(relative):
        raise Unavailable()
    try:
        original_root = os.path.abspath(root)
        root = os.path.realpath(original_root, strict=True)
        # A catalogue root is canonical when discovered; a later symlink swap
        # must not silently redirect this root to another workspace.
        if original_root != root:
            raise Unavailable()
        if allowed_roots is not None and not allowed_root(root,allowed_roots):
            raise Unavailable()
        private_roots = [os.path.realpath(Path.home()/'.claude/projects'), os.path.realpath(Path.home()/'.codex/sessions')]
        if any(os.path.commonpath((root, private)) == private for private in private_roots):
            raise Unavailable()
        real = os.path.realpath(os.path.join(root,relative), strict=True)
        if os.path.commonpath((root,real)) != root or excluded(os.path.relpath(real,root)):
            raise Unavailable()
        # Open each resolved component with NOFOLLOW to avoid a symlink swap after realpath.
        parts = Path(os.path.relpath(real,root)).parts
        # Traverse root and target by directory descriptor; every component is no-follow.
        fd = os.open('/', os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
        try:
            for root_part in Path(root).parts[1:]:
                child=os.open(root_part,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW,dir_fd=fd)
                os.close(fd)
                fd=child
            for index, part in enumerate(parts):
                if part == '.':
                    continue
                flags = os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK
                if index < len(parts)-1 or directory:
                    flags |= os.O_DIRECTORY
                child = os.open(part, flags, dir_fd=fd)
                os.close(fd)
                fd = child
            info = os.fstat(fd)
            if directory and not stat.S_ISDIR(info.st_mode):
                raise Unavailable()
            if not directory and not stat.S_ISREG(info.st_mode):
                raise Unavailable()
            # An inode with another name can also be linked outside this root.
            if not directory and info.st_nlink != 1:
                raise Unavailable()
            return fd, info
        except BaseException:
            os.close(fd)
            raise
    except (OSError, ValueError):
        raise Unavailable() from None


def image_type(name, data):
    ext = Path(name).suffix.lower()
    if ext == '.png' and data.startswith(b'\x89PNG\r\n\x1a\n'): return 'image/png'
    if ext in ('.jpg','.jpeg') and data.startswith(b'\xff\xd8\xff'): return 'image/jpeg'
    if ext == '.gif' and data.startswith((b'GIF87a',b'GIF89a')): return 'image/gif'
    if ext == '.webp' and len(data)>=12 and data[:4]==b'RIFF' and data[8:12]==b'WEBP': return 'image/webp'
    if ext == '.svg' and b'<svg' in data[:1024].lower(): return 'image/svg+xml'
    return None


def read_preview(root, relative, max_bytes=MAX_BYTES, allowed_roots=None):
    fd, info = safe_open(root, relative, allowed_roots=allowed_roots)
    try:
        if info.st_size > max_bytes:
            return info, 'none', None, 'too_large'
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            data = stream.read(max_bytes+1)
        if len(data)>max_bytes:
            return info, 'none', None, 'too_large'
        kind = image_type(relative, data)
        if kind:
            return info, 'image', data, kind
        try:
            text = data.decode('utf-8')
            if '\0' in text:
                raise ValueError()
        except (UnicodeDecodeError, ValueError):
            return info, 'none', None, 'binary'
        return info, 'text', text, None
    finally:
        os.close(fd)
