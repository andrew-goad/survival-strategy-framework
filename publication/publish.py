"""Publish Andrew's approved, byte-pinned release from a dedicated publisher branch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPO = 'andrew-goad/survival-strategy-framework'
TAG = 'v1.0.0'
TITLE = 'Survival Strategy Framework 1.0.0 — Four decisions about timing'
BASE = '620991e428942b0cc09faaafc111670ad35deca2'
TREE = '905fad9c90fb5cc70ada707b2ace989853ad1f8c'
EXPECTED = {
    'Survival_Strategy_Four_Stories.zip': '5bdc915e6e043afc04eaeb60d14fc3793857676f440b5341af8c0e642bf0c015',
    'Survival_Strategy_Four_Stories_Preview.pdf': '9b08a68efff0f020c35d8148165194a584e6256cd923fda90e76e4db12249d7d',
    'Survival_Strategy_Four_Stories_Validation.zip': '6dcb38cf4485819a2ee85e39bfb397060bcf5181c28c700083cc52f27026ca69',
    'SHA256SUMS.txt': '20a251159f3153dad87b1249ac2424fc822ad189355efc0c6cb5bc63ac85efb0',
}
NOTES_SHA = 'c32d18d1c54efc34d7d951a44761b15a9450fca5afbc1c9096a436b951790038'
API = 'https://api.github.com/repos/' + REPO
UPLOADS = 'https://uploads.github.com/repos/' + REPO
MEDIA = {'.zip':'application/zip', '.pdf':'application/pdf', '.txt':'text/plain'}
HERE = Path(__file__).resolve().parent

def require(condition, message):
    if not condition:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

class StripAuth(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        redirected = super().redirect_request(request, fp, code, msg, headers, newurl)
        if redirected and urlsplit(newurl).hostname != urlsplit(request.full_url).hostname:
            redirected.remove_header('Authorization')
        return redirected

class ReleasesAPI:
    def __init__(self, token):
        self.token = token
        self.http = build_opener(StripAuth())

    def call(self, route, method='GET', payload=None, *, file=None, read_asset=False, allow_missing=False):
        target = (UPLOADS if file else API) + route
        headers = {'User-Agent':'survival-strategy-v1-publication', 'X-GitHub-Api-Version':'2022-11-28',
                   'Authorization':'Bearer ' + self.token,
                   'Accept':'application/octet-stream' if read_asset else 'application/vnd.github+json'}
        data = None
        if payload is not None:
            data = json.dumps(payload).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        if file is not None:
            data = file.read_bytes()
            headers['Content-Type'] = MEDIA[file.suffix]
        try:
            with self.http.open(Request(target, data=data, headers=headers, method=method), timeout=120) as res:
                result = res.read()
        except HTTPError as exc:
            if allow_missing and exc.code == 404:
                return None
            raise RuntimeError(f'{method} {route.split("?")[0]} returned {exc.code}.') from None
        return result if read_asset else json.loads(result) if result else None

def verify(folder):
    notes = (folder/'RELEASE_NOTES.md').read_bytes()
    require(sha(notes) == NOTES_SHA, 'Release description differs.')
    files = folder/'assets'
    require({p.name for p in files.iterdir()} == set(EXPECTED), 'Release asset list differs.')
    for name, digest in EXPECTED.items():
        require(sha((files/name).read_bytes()) == digest, 'Asset differs: ' + name)
    return notes.decode('utf-8')

def publish(api, folder, source):
    body = verify(folder)
    require(re.fullmatch('[0-9a-f]{40}', source), 'Missing sealed source commit.')
    current = api.call('/git/ref/heads/main')
    require(current['object']['sha'] == source, 'Public main is not at the approved source.')
    commit = api.call('/git/commits/' + source)
    require(commit['sha'] == source and commit['tree']['sha'] == TREE, 'Source Git tree differs.')
    require([p['sha'] for p in commit['parents']] == [BASE], 'Historical public parent differs.')

    tag_ref = '/git/ref/tags/' + TAG
    tag = api.call(tag_ref, allow_missing=True)
    if tag is None:
        api.call('/git/refs','POST',{'ref':'refs/tags/'+TAG, 'sha':source})
        tag = api.call(tag_ref)
    require(tag['object'] == {'sha':source, 'type':'commit', 'url':API + '/git/commits/'+source}
            or (tag['object']['sha'] == source and tag['object']['type'] == 'commit'), 'Existing tag points elsewhere.')

    releases = api.call('/releases?per_page=100')
    match = [r for r in releases if r['tag_name'] == TAG]
    require(len(match) <= 1, 'Ambiguous release for this tag.')
    if match:
        release = match[0]
        require(release['name'] == TITLE and release['body'].replace('\r\n','\n').rstrip('\n') == body.rstrip('\n')
                and not release['prerelease'], 'Existing release metadata differs.')
    else:
        release = api.call('/releases','POST',{'tag_name':TAG,'target_commitish':source,'name':TITLE,'body':body,
                                               'draft':True,'prerelease':False})
    rel = '/releases/' + str(release['id'])
    def remote_files():
        listed = api.call(rel+'/assets?per_page=100')
        require(len({a['name'] for a in listed}) == len(listed), 'Duplicate release asset name.')
        return {a['name']:a for a in listed}
    installed = remote_files()
    require(set(installed) <= set(EXPECTED), 'Unexpected asset on release.')
    for name, digest in EXPECTED.items():
        asset = installed.get(name)
        if asset is not None:
            if release['draft'] and asset['state'] == 'starter' and asset['size'] == 0:
                # GitHub can leave this empty placeholder after an interrupted upload.
                api.call('/releases/assets/'+str(asset['id']),'DELETE')
                asset = None
        if asset is None:
            require(release['draft'], 'Published release missing approved asset: '+name)
            asset = api.call(rel+'/assets?name='+quote(name),'POST',file=folder/'assets'/name)
        require(asset['state']=='uploaded' and asset['size']==(folder/'assets'/name).stat().st_size,'Incomplete upload: '+name)
        data = api.call('/releases/assets/'+str(asset['id']),read_asset=True)
        require(sha(data)==digest,'Downloaded release asset differs: '+name)
    require(set(remote_files()) == set(EXPECTED), 'Final release asset names differ.')
    if release['draft']:
        release = api.call(rel,'PATCH',{'draft':False,'make_latest':'true'})
    require(not release['draft'] and release['tag_name'] == TAG, 'Release is still a draft.')
    return release['html_url']

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-only',action='store_true')
    args=parser.parse_args()
    if args.verify_only:
        verify(HERE)
        print('Verified four staged assets and the release notes.')
    else:
        print(publish(ReleasesAPI(os.environ['GH_TOKEN']),HERE,(HERE/'source.sha').read_text().strip()))
