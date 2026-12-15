import asyncio
import os
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

from fastapi import FastAPI

from ai_receptionist.web import app, get_local_pipeline, lifespan


class ProviderLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_application_start_does_not_load_unused_local_models(self):
        test_app = FastAPI()
        with patch("ai_receptionist.web.LocalVoicePipeline") as local_pipeline:
            async with lifespan(test_app):
                self.assertIsNone(test_app.state.pipeline)
                local_pipeline.assert_not_called()
            local_pipeline.assert_not_called()

    async def test_local_provider_is_loaded_once_on_first_request(self):
        app.state.pipeline = None
        app.state.pipeline_lock = asyncio.Lock()
        pipeline = object()
        try:
            with (
                patch("ai_receptionist.web.LocalVoicePipeline", return_value=pipeline) as factory,
                patch("ai_receptionist.web.Settings.from_environment", return_value=object()),
            ):
                first, second = await asyncio.gather(
                    get_local_pipeline(), get_local_pipeline()
                )
            self.assertIs(first, pipeline)
            self.assertIs(second, pipeline)
            factory.assert_called_once()
        finally:
            app.state.pipeline = None


class EnvironmentStartupTests(unittest.TestCase):
    def test_web_runner_loads_env_before_reading_port(self):
        from ai_receptionist import web

        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(
                web,
                "load_dotenv",
                side_effect=lambda: os.environ.__setitem__("RECEPTIONIST_WEB_PORT", "8766"),
            ),
            patch.object(web.uvicorn, "run") as run_server,
        ):
            web.run()
        run_server.assert_called_once_with(web.app, host="127.0.0.1", port=8766, log_level="info")

    def test_terminal_entrypoint_loads_env_before_settings(self):
        events = []
        with patch.dict(sys.modules, {"sounddevice": ModuleType("sounddevice")}):
            from ai_receptionist import main

            with (
                patch.object(main, "load_dotenv", side_effect=lambda: events.append("dotenv")),
                patch.object(
                    main.Settings,
                    "from_environment",
                    side_effect=lambda: events.append("settings") or main.Settings(),
                ),
                patch.object(main, "LocalWhisper"),
                patch.object(main, "LocalLlamaResponder"),
                patch.object(main, "LocalKokoro") as kokoro,
                patch.object(main, "EnergyTurnDetector") as detector,
            ):
                detector.return_value.utterances.return_value = ()
                main.main()

        self.assertEqual(events, ["dotenv", "settings"])
        kokoro.return_value.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
