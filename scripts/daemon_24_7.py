#!/usr/bin/env python3
"""
24/7 Daemon — Main Orchestrator Loop
Runs continuously, advances stages automatically, handles 19:00 approval gate,
15-min reply polling, 72h analytics trigger, crash recovery with exponential backoff.
"""

import json
import sys
import os
import time
import signal
import subprocess
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Callable

PIPELINE_DIR = Path(__file__).parent.parent / "pipeline"
SYSTEM_STATE_FILE = PIPELINE_DIR / "system_state.json"
CONTENT_MAP_FILE = PIPELINE_DIR / "content_map.json"

# Stage execution order (auto-advancing stages)
AUTO_STAGES = [
    "01_research",
    "02_hook",
    "03_strategy",
    "04_script",
    "05_fact_style",
    "06_video",
    "07_frame_check",
]

# Stages that require human intervention or special handling
SPECIAL_STAGES = {
    "08_cover_caption": "awaiting_approval",
    "09_reply": "polling",
    "10_analytics": "waiting_72h",
    "11_lesson": "auto",
}

# Stage to script mapping
STAGE_SCRIPTS = {
    "01_research": "outlier_scanner.py",
    "02_hook": None,  # Hook agent runs via subagent
    "03_strategy": None,  # Strategy agent runs via subagent
    "04_script": None,  # Script agent runs via subagent
    "05_fact_style": None,  # Fact-style agent runs via subagent
    "06_video": "build_video.py",
    "07_frame_check": None,  # Frame check agent runs via subagent
    "08_cover_caption": "package_and_notify.py",
    "09_reply": "reply_and_dm.py",
    "10_analytics": "pull_analytics.py",
    "11_lesson": None,  # Lesson agent runs via subagent
}

# Agent types for subagent stages
STAGE_AGENTS = {
    "02_hook": "hook-agent",
    "03_strategy": "strategy-agent",
    "04_script": "script-agent",
    "05_fact_style": "fact-style-agent",
    "07_frame_check": "frame-check-agent",
    "11_lesson": "lesson-agent",
}


class Daemon:
    def __init__(self, dry_run: bool = False, verbose: bool = False):
        self.dry_run = dry_run
        self.verbose = verbose
        self.running = True
        self.current_backoff = 1  # seconds
        self.max_backoff = 300  # 5 minutes
        self.setup_signals()

    def setup_signals(self):
        """Handle graceful shutdown"""
        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

    def _shutdown(self, signum, frame):
        print(f"\n[Daemon] Shutdown signal received ({signum})")
        self.running = False

    def log(self, msg: str):
        """Log with timestamp"""
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{ts}] {msg}")

    def load_state(self) -> Dict:
        if SYSTEM_STATE_FILE.exists():
            with open(SYSTEM_STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def save_state(self, state: Dict):
        SYSTEM_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(SYSTEM_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)

    def load_content_map(self) -> Dict:
        if CONTENT_MAP_FILE.exists():
            with open(CONTENT_MAP_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def run_script(self, script_name: str, args: list = None) -> bool:
        """Run a Python worker script"""
        script_path = Path(__file__).parent / script_name
        if not script_path.exists():
            self.log(f"[Error] Script not found: {script_path}")
            return False

        cmd = [sys.executable, str(script_path)]
        if args:
            cmd.extend(args)

        if self.dry_run:
            self.log(f"[DryRun] Would run: {' '.join(cmd)}")
            return True

        self.log(f"[Run] {' '.join(cmd)}")
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            if result.stdout:
                for line in result.stdout.strip().split('\n'):
                    self.log(f"  {line}")
            if result.stderr:
                for line in result.stderr.strip().split('\n'):
                    self.log(f"  [stderr] {line}")
            return result.returncode == 0
        except subprocess.TimeoutExpired:
            self.log(f"[Error] Script timed out: {script_name}")
            return False
        except Exception as e:
            self.log(f"[Error] Script failed: {e}")
            return False

    def run_subagent(self, agent_name: str) -> bool:
        """Run a subagent via the agent system (placeholder - actual invocation is external)"""
        self.log(f"[Subagent] Would invoke: {agent_name}")
        # In actual implementation, this would use the Agent tool
        # For now, we just advance stage - the subagent runs externally
        return True

    def is_time_for_approval(self) -> bool:
        """Check if it's 19:00 (7 PM) for the approval gate"""
        now = datetime.now()
        return now.hour == 19 and now.minute == 0

    def time_until_approval(self) -> int:
        """Seconds until next 19:00"""
        now = datetime.now()
        today_19 = now.replace(hour=19, minute=0, second=0, microsecond=0)
        if now >= today_19:
            tomorrow = today_19 + timedelta(days=1)
            return int((tomorrow - now).total_seconds())
        return int((today_19 - now).total_seconds())

    def is_analytics_due(self, state: Dict) -> bool:
        """Check if 72h analytics is due"""
        analytics_due = state.get("timestamps", {}).get("analytics_due_at")
        if not analytics_due:
            return False
        try:
            due_dt = datetime.fromisoformat(analytics_due.replace("Z", "+00:00"))
            return datetime.utcnow() >= due_dt
        except:
            return False

    def should_run_reply_poll(self, state: Dict) -> bool:
        """Check if 15-min reply poll is due"""
        if state.get("current_stage") != "09_reply":
            return False
        engagement_log = self.load_engagement_log()
        last_poll = engagement_log.get("last_poll")
        if not last_poll:
            return True
        try:
            last = datetime.fromisoformat(last_poll.replace("Z", "+00:00"))
            return (datetime.utcnow() - last).total_seconds() >= 900  # 15 min
        except:
            return True

    def load_engagement_log(self) -> Dict:
        log_file = PIPELINE_DIR / "engagement_log.json"
        if log_file.exists():
            with open(log_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def execute_stage(self, stage: str, state: Dict) -> bool:
        """Execute a single pipeline stage"""
        self.log(f"[Stage] Executing {stage}")

        # Handle special stages
        if stage == "08_cover_caption":
            # Run packaging script (preview only - waits for approval)
            return self.run_script("package_and_notify.py", ["--preview-only"])

        elif stage == "09_reply":
            # Run reply polling
            return self.run_script("reply_and_dm.py", ["--once"])

        elif stage == "10_analytics":
            # Run analytics
            return self.run_script("pull_analytics.py")

        elif stage == "11_lesson":
            # Run lesson agent (subagent)
            return self.run_subagent("lesson-agent")

        # Auto-advancing stages with scripts
        script = STAGE_SCRIPTS.get(stage)
        if script:
            return self.run_script(script)

        # Subagent stages
        agent = STAGE_AGENTS.get(stage)
        if agent:
            return self.run_subagent(agent)

        self.log(f"[Warning] No handler for stage: {stage}")
        return False

    def advance_stage(self, state: Dict) -> str:
        """Determine next stage based on current state"""
        current = state.get("current_stage", "01_research")

        # Check special conditions first
        if current == "08_cover_caption":
            # Check if approved
            approval = state.get("packaging", {}).get("approval_status")
            if approval == "approved":
                return "09_reply"
            elif approval == "rejected":
                # Bounce back to script rewrite
                return "04_script"
            else:
                # Still awaiting approval
                return current

        elif current == "09_reply":
            # Check if 72h analytics is due
            if self.is_analytics_due(state):
                return "10_analytics"
            return current

        elif current == "10_analytics":
            # Analytics script advances to 11_lesson on completion
            return current

        elif current == "11_lesson":
            # Lesson agent advances to 01_research on completion
            return "01_research"

        elif current == "07_frame_check":
            # Frame check agent advances to 08_cover_caption on completion
            return current

        elif current == "05_fact_style":
            # Fact-style agent advances to 06_video or bounces to 04_script
            fact_status = state.get("script", {}).get("fact_check_status")
            if fact_status == "verified":
                return "06_video"
            elif fact_status == "flagged":
                return "04_script"
            return current

        # Auto-advancing linear stages
        try:
            idx = AUTO_STAGES.index(current)
            if idx + 1 < len(AUTO_STAGES):
                return AUTO_STAGES[idx + 1]
        except ValueError:
            pass

        return "01_research"

    def check_and_recover(self):
        """Crash recovery: ensure state is consistent"""
        state = self.load_state()
        current = state.get("current_stage", "01_research")

        # Validate state consistency
        if current == "06_video" and not state.get("video_path"):
            self.log("[Recovery] Stage 06 but no video_path, staying at 06")
        elif current == "07_frame_check" and not state.get("media", {}).get("clean_video_path"):
            self.log("[Recovery] Stage 07 but no clean_video_path, staying at 07")
        elif current == "09_reply" and not state.get("timestamps", {}).get("published_at"):
            self.log("[Recovery] Stage 09 but not published, moving to 08")
            state["current_stage"] = "08_cover_caption"
            self.save_state(state)
        elif current == "10_analytics" and not state.get("timestamps", {}).get("analytics_due_at"):
            self.log("[Recovery] Stage 10 but no analytics_due_at, moving to 09")
            state["current_stage"] = "09_reply"
            self.save_state(state)

    def run(self):
        """Main daemon loop"""
        self.log("=" * 60)
        self.log("Daemon started - 24/7 Content Pipeline")
        self.log("=" * 60)

        # Initial recovery check
        self.check_and_recover()

        while self.running:
            try:
                state = self.load_state()
                current = state.get("current_stage", "01_research")

                self.log(f"[Loop] Current stage: {current}")

                # Handle approval gate (08_cover_caption) at 19:00
                if current == "08_cover_caption":
                    approval = state.get("packaging", {}).get("approval_status")
                    if approval == "awaiting_approval":
                        if self.is_time_for_approval():
                            self.log("[Gate] 19:00 approval window - package ready for review")
                            # In real usage, human reviews and runs publish_system.py --yes
                            # Daemon just waits
                        else:
                            secs = self.time_until_approval()
                            self.log(f"[Gate] Next approval window in {secs//60} min {secs%60} sec")
                    elif approval == "approved":
                        self.log("[Gate] Approved - advancing to 09_reply")
                        state["current_stage"] = "09_reply"
                        self.save_state(state)
                    elif approval == "rejected":
                        self.log("[Gate] Rejected - bouncing to 04_script")
                        state["current_stage"] = "04_script"
                        state["script"]["fact_check_status"] = "pending"
                        state["script"]["rewrite_count"] = state.get("script", {}).get("rewrite_count", 0) + 1
                        self.save_state(state)
                    # If still awaiting_approval and not 19:00, do nothing (wait)

                # Handle 09_reply polling (every 15 min)
                elif current == "09_reply":
                    if self.should_run_reply_poll(state):
                        self.log("[Poll] Running 15-min reply poll")
                        self.execute_stage("09_reply", state)
                    else:
                        self.log("[Poll] Not time yet, waiting...")

                # Handle 10_analytics (72h trigger)
                elif current == "10_analytics":
                    if self.is_analytics_due(state):
                        self.log("[Analytics] 72h due - running analytics")
                        self.execute_stage("10_analytics", state)
                    else:
                        self.log("[Analytics] Not 72h yet, waiting...")

                # Handle normal stage execution
                else:
                    success = self.execute_stage(current, state)
                    if success:
                        # Reload state after execution (scripts may have advanced it)
                        new_state = self.load_state()
                        new_stage = new_state.get("current_stage")
                        if new_stage != current:
                            self.log(f"[Advance] Stage advanced: {current} -> {new_stage}")
                        else:
                            # Advance manually if script didn't
                            next_stage = self.advance_stage(new_state)
                            if next_stage != current:
                                self.log(f"[Advance] Auto-advancing: {current} -> {next_stage}")
                                new_state["current_stage"] = next_stage
                                self.save_state(new_state)
                    else:
                        self.log(f"[Error] Stage {current} failed, will retry with backoff")
                        time.sleep(self.current_backoff)
                        self.current_backoff = min(self.current_backoff * 2, self.max_backoff)
                        continue

                # Reset backoff on success
                self.current_backoff = 1

                # Sleep between loop iterations
                # Shorter sleep for active stages, longer for waiting stages
                if current in ["08_cover_caption", "09_reply", "10_analytics"]:
                    sleep_time = 60  # Check every minute for gates
                else:
                    sleep_time = 30  # Check every 30s for auto stages

                for _ in range(sleep_time):
                    if not self.running:
                        break
                    time.sleep(1)

            except KeyboardInterrupt:
                break
            except Exception as e:
                self.log(f"[Error] Loop error: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(self.current_backoff)
                self.current_backoff = min(self.current_backoff * 2, self.max_backoff)

        self.log("[Daemon] Stopped")


def main():
    parser = argparse.ArgumentParser(description="24/7 Content Pipeline Daemon")
    parser.add_argument("--dry-run", action="store_true", help="Don't actually run scripts")
    parser.add_argument("--verbose", action="store_true", help="Verbose logging")
    parser.add_argument("--once", action="store_true", help="Run one iteration and exit")
    args = parser.parse_args()

    daemon = Daemon(dry_run=args.dry_run, verbose=args.verbose)

    if args.once:
        state = daemon.load_state()
        current = state.get("current_stage", "01_research")
        daemon.log(f"[Once] Running stage: {current}")
        daemon.execute_stage(current, state)
    else:
        daemon.run()


if __name__ == "__main__":
    main()