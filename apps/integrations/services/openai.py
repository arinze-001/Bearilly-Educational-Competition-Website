import base64

from apps.integrations.services.base import (
    BaseIntegrationConnector,
    IntegrationConnectionError,
)


class OpenAIConnector(BaseIntegrationConnector):
    """Connector for the OpenAI API."""

    base_url = "https://api.openai.com/v1"
    default_model = "gpt-4.1-mini"

    def get_headers(self):
        api_key = self.credentials.get("api_key")

        if not api_key:
            raise IntegrationConnectionError(
                "OpenAI API key is missing."
            )

        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    def test_connection(self):
        response = self.request(
            "GET",
            f"{self.base_url}/models",
            headers=self.get_headers(),
        )

        try:
            result = response.json()
        except ValueError as exc:
            raise IntegrationConnectionError(
                "OpenAI returned an invalid response."
            ) from exc

        if not isinstance(result, dict) or "data" not in result:
            raise IntegrationConnectionError(
                "OpenAI returned an unexpected response."
            )

        return {
            "success": True,
            "message": "OpenAI connection successful.",
            "provider": "OpenAI",
            "models_available": len(result["data"]),
        }

    def assess_video_frames(
        self,
        frames,
        assessment_prompt,
        model=None,
    ):
        """
        Submit representative video frames for visual assessment.

        Frames must be raw image bytes. They are encoded as JPEG
        data URLs before being submitted to the Responses API.
        """

        if not frames:
            raise IntegrationConnectionError(
                "No video frames were supplied for assessment."
            )

        content = [
            {
                "type": "input_text",
                "text": assessment_prompt,
            }
        ]

        for frame in frames:
            if not isinstance(frame, bytes) or not frame:
                raise IntegrationConnectionError(
                    "An extracted video frame is invalid."
                )

            encoded = base64.b64encode(frame).decode("ascii")

            content.append({
                "type": "input_image",
                "image_url": (
                    f"data:image/jpeg;base64,{encoded}"
                ),
                "detail": "low",
            })

        selected_model = (
            model
            or self.configuration.get("model")
            or self.default_model
        )

        payload = {
            "model": selected_model,
            "input": [
                {
                    "role": "user",
                    "content": content,
                }
            ],
            "text": {
                "format": {
                    "type": "json_object",
                }
            },
            "max_output_tokens": 1200,
        }

        response = self.request(
            "POST",
            f"{self.base_url}/responses",
            headers=self.get_headers(),
            json=payload,
        )

        try:
            result = response.json()
        except ValueError as exc:
            raise IntegrationConnectionError(
                "OpenAI returned an invalid assessment response."
            ) from exc

        if not isinstance(result, dict):
            raise IntegrationConnectionError(
                "OpenAI returned an unexpected assessment response."
            )

        output_text = result.get("output_text")

        if not output_text:
            output_parts = []

            for item in result.get("output", []):
                for part in item.get("content", []):
                    if part.get("type") == "output_text":
                        output_parts.append(part.get("text", ""))

            output_text = "\n".join(output_parts)

        if not output_text:
            raise IntegrationConnectionError(
                "OpenAI returned no assessment content."
            )

        return {
            "model": selected_model,
            "response_id": result.get("id", ""),
            "output_text": output_text,
        }