"""Process RSS sampling; separates Python from local Ollama host processes."""
import threading

import psutil


def ollama_rss_mb():
    total = 0
    # Current Ollama starts a separately named llama-server child. Include its
    # descendants, while avoiding memory queries for unrelated system processes.
    processes = list(psutil.process_iter(['name', 'pid', 'ppid']))
    selected = {p.info['pid'] for p in processes if 'ollama' in (p.info['name'] or '').lower()}
    while True:
        children = {p.info['pid'] for p in processes if p.info['ppid'] in selected}
        added = children - selected
        if not added:
            break
        selected.update(added)
    for proc in processes:
        try:
            if proc.info['pid'] in selected:
                total += proc.memory_info().rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return total / 1024**2


class MemoryMonitor:
    def __init__(self):
        self.process = psutil.Process()
        self.baseline_mb = self.process.memory_info().rss / 1024**2
        self.peak_mb = self.baseline_mb
        self.ollama_peak_mb = 0
        self.stop_event = threading.Event()

    def __enter__(self):
        def sample():
            count = 0
            while not self.stop_event.is_set():
                self.peak_mb = max(self.peak_mb, self.process.memory_info().rss / 1024**2)
                if count % 20 == 0:
                    self.ollama_peak_mb = max(self.ollama_peak_mb, ollama_rss_mb())
                count += 1
                self.stop_event.wait(.25)
        self.thread = threading.Thread(target=sample, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop_event.set()
        self.thread.join(timeout=2)

    def result(self):
        return {'python_baseline_rss_mb': self.baseline_mb, 'python_peak_sampled_rss_mb': self.peak_mb,
                'ollama_host_peak_sampled_rss_mb': self.ollama_peak_mb,
                'python_sampling_interval_s': .25, 'ollama_sampling_interval_s': 5,
                'ollama_process_scope': 'Processes named Ollama and their descendants, including the llama-server runner.',
                'caveat': 'RSS samples are process memory, not exclusive allocations or GPU VRAM; Ollama may serve other local work.'}
