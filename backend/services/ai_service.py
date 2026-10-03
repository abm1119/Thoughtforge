import os

import cohere  # type: ignore[import]
import groq  # type: ignore[import]
from dotenv import load_dotenv  # pyright: ignore[reportAttributeAccessIssue]

load_dotenv()


class AIService:
    def __init__(
        self,
        api_key: str | None = None,
        model: str = "openai/gpt-oss-120b",
        provider: str = "groq",
        timeout: float = 120.0,
    ):
        self.provider = provider.lower()
        self.model = model
        self.timeout = timeout

        if self.provider == "groq":
            self.api_key = api_key or os.getenv("GROQ_API_KEY")
            self.client = (
                groq.Groq(api_key=self.api_key, timeout=self.timeout)
                if self.api_key
                else None
            )
        elif self.provider == "cohere":
            self.api_key = api_key or os.getenv("COHERE_API_KEY")
            self.client = (
                cohere.ClientV2(api_key=self.api_key) if self.api_key else None
            )
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")

        self.mock_mode = not self.api_key

    def generate_content(
        self,
        session_data: dict,
        voice_profile: dict,
        content_types: list[str],
        apply_linkedin_framework: bool = False,
        apply_saved_tone: bool = True,
    ):
        if self.mock_mode:
            return self._mock_generation(session_data, content_types)

        results = []
        for ct in content_types:
            system_prompt, user_prompt = self._build_messages(
                session_data,
                voice_profile,
                ct,
                apply_linkedin_framework=apply_linkedin_framework,
                apply_saved_tone=apply_saved_tone,
            )
            response = self._call_ai(system_prompt, user_prompt)
            results.append({"content_type": ct, "content_body": response})
        return results

    def _build_messages(
        self,
        data: dict,
        profile: dict,
        content_type: str,
        apply_linkedin_framework: bool = False,
        apply_saved_tone: bool = True,
    ) -> tuple:
        linkedin_framework = ""
        if content_type == "LinkedIn Post" and apply_linkedin_framework:
            linkedin_framework = """
        LINKEDIN STRATEGY:
        Use a high-engagement structure:
        1. THE HOOK: A bold statement or a question that stops the scroll.
        2. THE TRANSITION: Connect the hook to today's journey.
        3. THE CORE: Share the insight, "Proof of Work," or "Lesson Learned."
        4. THE TAKEAWAY: One clear benefit for the reader.
        5. THE CALL TO ACTION (CTA): A conversational question to spark comments.
        """

        tone_text = (
            profile.get("tone_sample_text") or profile.get("tone_sample") or ""
        ).strip()
        tone_guidance = ""
        if apply_saved_tone and tone_text:
            tone_guidance = f"""
        TONE & STYLE REFERENCE (CRITICAL):
        Analyze and mimic the cadence, vocabulary, and sentence rhythm of this sample:
        ---
        {tone_text}
        ---
        """

        system_prompt = f"""
        You are a world-class content strategist and "Ghostwriter" for a high-impact creator.
        Task: Transform the provided raw daily notes into a world-class {content_type}.

        TARGET VOICE PROFILE:
        - Style: {profile.get("writing_style")}
        - Emoji Usage: {profile.get("use_emojis")}
        - Primary Audience: {profile.get("primary_audience")}
        - Core Topics: {profile.get("topics")}
        - Sentence Structure: {profile.get("sentence_structure")}
        
        {tone_guidance}
        
        {linkedin_framework}

        PLATFORM-SPECIFIC RULES:
        - LinkedIn Post: Professional yet authentic. Focus on value and networking.
        - Twitter Thread: Hook-first. Break into 3-7 numbered tweets. Use "---" between tweets.
        - Blog Article: Compelling headline, introduction, structured subheadings, and a conclusion.
        - YouTube Script: High-energy intro, clear teaching points, and a reminder to subscribe.

        GENERAL CONSTRAINTS:
        - DO NOT invent facts or events not mentioned in the Raw Input.
        - DO NOT include conversational filler like "Here is your post:".
        - Polish the language to be professional, engaging, and error-free.
        - Output ONLY the final content.
        """

        user_prompt = f"""
        USER RAW INPUT (Source of truth):
        {data.get("universal_capture")}
        """

        return system_prompt, user_prompt

    def _call_ai(self, system_prompt: str, user_prompt: str) -> str:
        try:
            messages: list[dict[str, str]] = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            if self.provider == "groq":
                client = self.client
                if client is None:
                    raise RuntimeError(
                        "Groq client is not initialized. Provide a valid GROQ_API_KEY."
                    )
                completion = client.chat.completions.create(
                    messages=messages,  # type: ignore
                    model=self.model,
                    temperature=0.7,
                    max_tokens=2048,
                )
                return completion.choices[0].message.content or ""
            elif self.provider == "cohere":
                client = self.client
                if client is None:
                    raise RuntimeError(
                        "Cohere client is not initialized. Provide a valid COHERE_API_KEY."
                    )
                response = client.chat.create(  # type: ignore
                    model=self.model,
                    messages=messages,
                    temperature=0.7,
                )
                return response.message.content[0].text
            else:
                return f"Error: Unsupported provider {self.provider}"
        except Exception as exc:
            return f"Error generating content via {self.provider}: {exc}"

    def _mock_generation(self, data: dict, types: list[str]):
        results = []
        preview = data.get("universal_capture") or data.get("raw_text") or "nothing"
        for ct in types:
            results.append({
                "content_type": ct,
                "content_body": f"[MOCK {self.provider.upper()} {self.model}] This is your {ct} based on: {preview[:60]}...",
            })
        return results
