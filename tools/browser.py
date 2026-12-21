"""Drives a headless Chromium-type browser through its debugging port, with the standard library only."""
import base64, json, os, shutil, socket, struct, subprocess, tempfile, time, urllib.request


class Browser:
    def __init__(self, program=os.environ.get('BROWSER_BIN', 'brave'), port=9334):
        self.profile = tempfile.mkdtemp(prefix='site-browser-')
        env = {k: v for k, v in os.environ.items() if k not in ('DISPLAY', 'WAYLAND_DISPLAY')}
        self.process = subprocess.Popen(
            [program, '--headless=new', '--disable-gpu', '--no-first-run', '--password-store=basic', '--hide-scrollbars',
             '--user-data-dir=' + self.profile, '--remote-debugging-port=%d' % port, 'about:blank'],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.time() + 15
        while True:
            try:
                pages = json.load(urllib.request.urlopen('http://127.0.0.1:%d/json/list' % port, timeout=1))
                page = next(p for p in pages if p['type'] == 'page')
                break
            except (OSError, StopIteration):
                if time.time() > end:
                    self.close()
                    raise RuntimeError('the browser did not start')
                time.sleep(0.1)
        path = page['webSocketDebuggerUrl'].split('/', 3)[3]
        self.socket = socket.create_connection(('127.0.0.1', port), timeout=20)
        self.socket.sendall(('GET /%s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                             'Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n'
                             % (path, port, base64.b64encode(os.urandom(16)).decode())).encode())
        self.file = self.socket.makefile('rb')
        while self.file.readline() not in (b'\r\n', b''):
            pass
        self.last_id = 0
        self.call('Page.enable')

    def _read_message(self):
        message = b''
        while True:
            first, second = self.file.read(2)
            length = second & 127
            if length == 126:
                length = struct.unpack('>H', self.file.read(2))[0]
            elif length == 127:
                length = struct.unpack('>Q', self.file.read(8))[0]
            data = self.file.read(length)
            if first & 15 in (0, 1, 2):
                message += data
                if first & 128:
                    return json.loads(message)

    def call(self, method, **parameters):
        self.last_id += 1
        data = json.dumps({'id': self.last_id, 'method': method, 'params': parameters}).encode()
        mask = os.urandom(4)
        self.socket.sendall(struct.pack('>BBQ', 0x81, 0x80 | 127, len(data)) + mask
                            + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
        while True:
            message = self._read_message()
            if message.get('id') == self.last_id:
                if 'error' in message:
                    raise RuntimeError('%s: %s' % (method, message['error']))
                return message['result']

    def evaluate(self, expression):
        result = self.call('Runtime.evaluate', expression=expression, returnByValue=True, awaitPromise=True)
        return result['result'].get('value')

    def open(self, url, width, height, scale=1, dark=None):
        self.call('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=scale, mobile=False)
        if dark is not None:
            self.call('Emulation.setEmulatedMedia',
                      features=[{'name': 'prefers-color-scheme', 'value': 'dark' if dark else 'light'}])
        self.call('Page.navigate', url=url)
        end = time.time() + 10
        while self.evaluate('location.href == %s && document.readyState' % json.dumps(url)) != 'complete':
            if time.time() > end:
                raise RuntimeError('not loaded: ' + url)
            time.sleep(0.05)
        self.evaluate('document.fonts.ready.then(() => 1)')

    def picture(self, path, whole_page=False):
        if whole_page:
            size = self.call('Page.getLayoutMetrics')['cssContentSize']
            self.call('Emulation.setDeviceMetricsOverride', width=int(size['width']), height=int(size['height']),
                      deviceScaleFactor=1, mobile=False)
            self.evaluate('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(1))))')
            self.call('Page.captureScreenshot', format='png')  # the first one after a change of size can repeat the page's top
        with open(path, 'wb') as file:
            file.write(base64.b64decode(self.call('Page.captureScreenshot', format='png')['data']))

    def close(self):
        self.process.terminate()
        self.process.wait(10)
        shutil.rmtree(self.profile, ignore_errors=True)
