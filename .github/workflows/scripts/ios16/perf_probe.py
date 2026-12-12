#!/usr/bin/env python3
"""Adds a one-line performance report to the ARMSX2 libretro core (run from the repo root).

Every ~0.5 s PCSX2 closes a measurement window; this prints that window through
RetroArch's log, e.g.
  @@PERF@@ speed=96% ee=11.2ms(67%) gs=7.9ms(47%) gsback=0.0ms vu=22% iop=3% gpu=9.1ms(55%) gpu_timer=1
so one minute of play shows which side is the limit: the EE CPU thread, the GS thread,
the VU thread or the GPU. Idempotent; fails loudly if the upstream code moved.
"""
import pathlib
import sys

PATH = pathlib.Path('pcsx2-libretro/Main.cpp')
OLD = "void Host::OnPerformanceMetricsUpdated()\n{\n}\n"
NEW = '''void Host::OnPerformanceMetricsUpdated()
{
	// Performance probe: print the last closed measurement window (about every 0.5 s).
	PerformanceMetrics::WindowSnapshot s;
	if (log_cb && PerformanceMetrics::TryGetWindowSnapshot(&s))
	{
		log_cb(RETRO_LOG_INFO,
			"@@PERF@@ seq=%u speed=%.0f%% ee=%.1fms(%.0f%%) gs=%.1fms(%.0f%%) gsback=%.1fms vu=%.0f%% iop=%.0f%% gpu=%.1fms(%.0f%%) gpu_timer=%d\\n",
			static_cast<unsigned>(s.sequence), static_cast<double>(s.speed),
			static_cast<double>(s.ee_ms), s.ee_usage,
			static_cast<double>(s.gs_ms), static_cast<double>(s.gs_usage),
			static_cast<double>(s.gs_back_ms), static_cast<double>(s.vu_usage),
			static_cast<double>(s.iop_usage),
			static_cast<double>(s.gpu_ms), static_cast<double>(s.gpu_usage),
			s.has_gpu_timer ? 1 : 0);
	}
}
'''


def main() -> int:
    text = PATH.read_text()
    if '@@PERF@@' in text:
        print('perf probe already applied')
        return 0
    if OLD not in text:
        print(f'{PATH}: Host::OnPerformanceMetricsUpdated() not found - upstream changed', file=sys.stderr)
        return 1
    PATH.write_text(text.replace(OLD, NEW, 1))
    print('perf probe added to', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main())
