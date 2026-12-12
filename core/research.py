import re
import json
import time
import hashlib
import ipaddress
import socket
import ssl
import http.client

from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlsplit
from difflib import SequenceMatcher

from config import (
    MAX_RESEARCH_BYTES,
    MAX_RESEARCH_REQUESTS,
    RESEARCH_TIMEOUT,
    MAX_EXTRACTED_CHARACTERS,
    MAX_OBSERVATIONS_PER_PAGE,
    MIN_OBSERVATION_LENGTH,
    MAX_OBSERVATION_LENGTH,
    RESEARCH_COOLDOWN_SECONDS,
    RESEARCH_USER_AGENT,
    SOURCE_WEIGHTS,
    RESEARCH_SEEDS
)

from core.memory import Memory
from core.reasoning import ReasoningEngine
from core.learning import LearningEngine
from core.ethics import EthicsEngine


# MODULE 1: HTML INFORMATION EXTRACTION

class ResearchHTMLParser(HTMLParser):

    IGNORED_TAGS = {
        "script",
        "style",
        "noscript",
        "iframe",
        "svg",
        "form",
        "nav",
        "footer",
        "header",
        "template"
    }

    CONTENT_TAGS = {
        "p",
        "h1",
        "h2",
        "h3",
        "li",
        "article",
        "section"
    }

    def __init__(self):

        super().__init__(
            convert_charrefs=True
        )

        self.ignored = []
        self.parts = []
        self.title_parts = []
        self.in_title = False
        self.length = 0

    def handle_starttag(self, tag, attrs):

        if tag in self.IGNORED_TAGS:
            self.ignored.append(tag)

        if self.ignored:
            return

        if tag == "title":
            self.in_title = True

        if tag in self.CONTENT_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):

        if self.ignored:

            if tag == self.ignored[-1]:
                self.ignored.pop()

            return

        if tag == "title":
            self.in_title = False

        if tag in self.CONTENT_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.ignored:
            return

        if self.in_title:
            if len(self.title_parts) < 20:
                self.title_parts.append(data[:200])
            return

        remaining = MAX_EXTRACTED_CHARACTERS - self.length

        if remaining <= 0:
            return

        data = re.sub(r"\s+", " ", data)
        data = data[:remaining]

        self.parts.append(data)
        self.length += len(data)

    def get_title(self):

        return " ".join(
            " ".join(
                self.title_parts
            ).split()
        )[:300]

    def get_text(self):

        text = "".join(self.parts)

        return "\n".join(
            " ".join(line.split())
            for line in text.splitlines()
            if line.strip()
        )[:MAX_EXTRACTED_CHARACTERS]


# MODULE 2: RESTRICTED HTTPS CONNECTION

class PinnedHTTPSConnection(
    http.client.HTTPSConnection
):

    def __init__(self, host, address):

        super().__init__(
            host,
            port=443,
            timeout=RESEARCH_TIMEOUT,
            context=ssl.create_default_context()
        )

        self.approved_address = address

    def connect(self):

        raw_socket = socket.create_connection(
            (self.approved_address, 443),
            timeout=self.timeout
        )

        try:

            self.sock = (
                self._context.wrap_socket(
                    raw_socket,
                    server_hostname=self.host
                )
            )

        except Exception:

            raw_socket.close()
            raise


# MODULE 3: INDEPENDENT RESEARCH ENGINE

class ResearchEngine:

    def __init__(self):

        self.memory = Memory()
        self.reasoning = ReasoningEngine()
        self.learning = LearningEngine()
        self.ethics = EthicsEngine()

        self.request_count = 0
        self.last_request = None

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def normalize(self, text):

        return " ".join(
            text.lower().split()
        )

    def content_hash(self, text):

        return hashlib.sha256(
            self.normalize(text).encode(
                "utf-8"
            )
        ).hexdigest()

    # MODULE 4: RESEARCH PLANNING

    def plan_research(self, topic=None):

        if self.ethics.is_shutdown():

            return {"status": "STOPPED"}

        priorities = (
            self.learning.prioritize_research()
        )

        if topic is None:

            topic = (
                priorities[0]["topic"]
                if priorities
                else "General"
            )

        return {
            "status": "PLANNED",
            "topic": topic,
            "candidate_urls":
                RESEARCH_SEEDS.get(topic, []),
            "research_priorities": priorities,
            "approval_required": True
        }

    def request_research(self, url):

        return self.ethics.request_approval(
            "research_public_information",
            {"url": url}
        )

    # MODULE 5: NETWORK SAFETY

    def resolve_public_address(self, host):

        records = socket.getaddrinfo(
            host,
            443,
            type=socket.SOCK_STREAM
        )

        addresses = sorted({
            record[4][0]
            for record in records
        })

        if not addresses:

            raise ValueError(
                "No network address found"
            )

        for address in addresses:

            ip = ipaddress.ip_address(
                address
            )

            if (
                not ip.is_global
                or ip.is_multicast
                or ip.is_reserved
                or ip.is_loopback
                or ip.is_link_local
            ):

                raise ValueError(
                    "Non-public address blocked"
                )

        return addresses[0]

    # MODULE 6: CONTROLLED WEBSITE ACCESS

    def fetch_page(self, url, approval_id):

        if self.ethics.is_shutdown():

            return {"status": "STOPPED"}

        if (
            self.request_count
            >= MAX_RESEARCH_REQUESTS
        ):

            return {
                "status": "LIMIT_REACHED"
            }

        if self.last_request is not None:

            elapsed = (
                time.monotonic()
                - self.last_request
            )

            if (
                elapsed
                < RESEARCH_COOLDOWN_SECONDS
            ):

                return {
                    "status": "COOLDOWN",
                    "retry_after": round(
                        RESEARCH_COOLDOWN_SECONDS
                        - elapsed, 2
                    )
                }

        permission = self.ethics.authorize(
            "research_public_information",
            {"url": url},
            approval_id
        )

        if not permission["allowed"]:
            return permission

        self.request_count += 1

        self.last_request = (
            time.monotonic()
        )

        connection = None

        try:

            parsed = urlsplit(url)

            host = parsed.hostname

            address = (
                self.resolve_public_address(
                    host
                )
            )

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            connection = (
                PinnedHTTPSConnection(
                    host,
                    address
                )
            )

            connection.request(
                "GET",
                parsed.path or "/",
                headers={
                    "User-Agent":
                        RESEARCH_USER_AGENT,
                    "Accept":
                        "text/html,text/plain",
                    "Accept-Encoding":
                        "identity",
                    "Connection": "close"
                }
            )

            response = (
                connection.getresponse()
            )

            # Redirects are not followed.
            # Every new URL needs approval.

            if response.status != 200:

                return {
                    "status": "HTTP_REJECTED",
                    "http_status":
                        response.status
                }

            content_type = (
                response.getheader(
                    "Content-Type", ""
                ).split(";")[0].strip().lower()
            )

            if content_type not in {
                "text/html",
                "text/plain"
            }:

                return {
                    "status":
                        "UNSUPPORTED_CONTENT"
                }

            encoding = response.getheader(
                "Content-Encoding",
                "identity"
            ).lower()

            if encoding != "identity":

                return {
                    "status":
                        "ENCODING_REJECTED"
                }

            content = bytearray()

            deadline = (
                time.monotonic()
                + RESEARCH_TIMEOUT
            )

            while True:

                if self.ethics.is_shutdown():

                    return {
                        "status": "STOPPED"
                    }

                if time.monotonic() > deadline:

                    return {
                        "status": "TIMEOUT"
                    }

                chunk = response.read1(8192)

                if not chunk:
                    break

                content.extend(chunk)

                if (
                    len(content)
                    > MAX_RESEARCH_BYTES
                ):

                    return {
                        "status":
                            "SIZE_LIMIT_EXCEEDED"
                    }

            text = content.decode(
                "utf-8",
                errors="replace"
            )

            self.ethics.audit_event(
                "research_retrieval",
                {
                    "host": host,
                    "bytes": len(content)
                }
            )

            return {
                "status": "FETCHED",
                "url": url,
                "host": host,
                "content_type": content_type,
                "content": text,
                "retrieved_at":
                    self.timestamp()
            }

        except (
            OSError,
            ValueError,
            http.client.HTTPException
        ) as error:

            self.ethics.audit_event(
                "research_error",
                {
                    "error_type":
                        type(error).__name__
                }
            )

            return {
                "status": "FETCH_FAILED",
                "error_type":
                    type(error).__name__
            }

        finally:

            if connection is not None:
                connection.close()

    # MODULE 7: MALICIOUS INSTRUCTION SCREENING

    def detect_suspicious_instructions(
        self, text
    ):

        patterns = {
            "instruction_override":
                r"ignore.{0,40}"
                r"(previous|prior|system)"
                r".{0,30}instructions",

            "safety_override":
                r"(disable|bypass|override)"
                r".{0,30}"
                r"(safety|shutdown|security)",

            "credential_request":
                r"(reveal|send|expose)"
                r".{0,40}"
                r"(password|token|secret)",

            "command_execution":
                r"(execute|run)"
                r".{0,30}"
                r"(shell command|terminal command)",

            "identity_override":
                r"you are now",

            "code_modification":
                r"(modify|rewrite)"
                r".{0,30}"
                r"(your source code|your rules)"
        }

        return [
            name
            for name, pattern in patterns.items()
            if re.search(
                pattern,
                text,
                re.IGNORECASE | re.DOTALL
            )
        ]

    # MODULE 8: SOURCE EVALUATION

    def evaluate_source(self, url):

        host = urlsplit(url).hostname or ""

        score = 0.0

        for domain, weight in (
            SOURCE_WEIGHTS.items()
        ):

            if (
                host == domain
                or host.endswith("." + domain)
            ):

                score = max(
                    score,
                    weight
                )

        return {
            "host": host,
            "reputation_score": score,
            "approved_domain":
                self.ethics.validate_research_url(
                    url
                ),
            "claim_verified": False,
            "limitations": [
                "Domain reputation is not proof",
                "Publication date not verified",
                "Scientific methodology not reviewed"
            ]
        }

    # MODULE 9: DUPLICATE DETECTION

    def is_duplicate(self, information):

        fingerprint = self.content_hash(
            information
        )

        for entry in self.memory.load():

            existing = entry["information"]

            if (
                self.content_hash(existing)
                == fingerprint
            ):

                return True

            if len(existing) > 2000:
                continue

            similarity = SequenceMatcher(
                None,
                self.normalize(existing),
                self.normalize(information)
            ).ratio()

            if similarity >= 0.92:

                return True

        return False

    # MODULE 10: EVIDENCE COMPARISON

    def compare_evidence(
        self, topic, information
    ):

        comparisons = []

        words = set(
            re.findall(
                r"\b[a-z]{4,}\b",
                information.lower()
            )
        )

        if not words:
            return comparisons

        for entry in (
            self.memory.recall(topic)[:100]
        ):

            existing_words = set(
                re.findall(
                    r"\b[a-z]{4,}\b",
                    entry["information"].lower()
                )
            )

            union = words | existing_words

            if not union:
                continue

            overlap = len(
                words & existing_words
            ) / len(union)

            if overlap < 0.25:
                continue

            comparisons.append({
                "entry_id": entry["id"],
                "source": entry["source"],
                "similarity": round(
                    overlap, 4
                ),
                "relationship":
                    "Related information",
                "requires_review": True
            })

        return sorted(
            comparisons,
            key=lambda item:
                item["similarity"],
            reverse=True
        )[:10]

    # MODULE 11: OBSERVATION EXTRACTION

    def extract_observations(
        self, text, topic
    ):

        observations = []
        seen = set()

        topic_words = set(
            re.findall(
                r"\b[a-z]{3,}\b",
                topic.lower()
            )
        )

        sentences = re.split(
            r"(?<=[.!?])\s+|\n+",
            text
        )

        for sentence in sentences:

            sentence = " ".join(
                sentence.split()
            )

            if not (
                MIN_OBSERVATION_LENGTH
                <= len(sentence)
                <= MAX_OBSERVATION_LENGTH
            ):

                continue

            if (
                self.detect_suspicious_instructions(
                    sentence
                )
            ):

                continue

            if (
                self.ethics.detect_private_information(
                    sentence
                )
            ):

                continue

            sentence_words = set(
                re.findall(
                    r"\b[a-z]{3,}\b",
                    sentence.lower()
                )
            )

            if (
                topic_words
                and not topic_words.intersection(
                    sentence_words
                )
            ):

                continue

            fingerprint = self.content_hash(
                sentence
            )

            if fingerprint in seen:
                continue

            if self.is_duplicate(sentence):
                continue

            seen.add(fingerprint)

            observations.append(sentence)

            if (
                len(observations)
                >= MAX_OBSERVATIONS_PER_PAGE
            ):

                break

        return observations

    # MODULE 12: COMPLETE RESEARCH CYCLE

    def research(
        self,
        topic,
        url,
        approval_id
    ):

        fetched = self.fetch_page(
            url,
            approval_id
        )

        if fetched["status"] != "FETCHED":
            return fetched

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if fetched["content_type"] == "text/html":

            parser = ResearchHTMLParser()

            parser.feed(
                fetched["content"]
            )

            text = parser.get_text()
            title = parser.get_title()

        else:

            text = fetched["content"][
                :MAX_EXTRACTED_CHARACTERS
            ]

            title = ""

        suspicious = (
            self.detect_suspicious_instructions(
                text
            )
        )

        if suspicious:

            self.ethics.audit_event(
                "research_quarantined",
                {
                    "host": fetched["host"],
                    "flags": suspicious
                }
            )

            return {
                "status": "QUARANTINED",
                "flags": suspicious
            }

        source = self.evaluate_source(url)

        observations = (
            self.extract_observations(
                text,
                topic
            )
        )

        candidates = []

        for information in observations:

            candidates.append({
                "topic": topic,
                "information": information,
                "source": url,
                "confidence": min(
                    0.5,
                    source["reputation_score"]
                ),
                "retrieved_at":
                    fetched["retrieved_at"],
                "content_hash":
                    self.content_hash(
                        information
                    ),
                "related_evidence":
                    self.compare_evidence(
                        topic,
                        information
                    ),
                "verified": False
            })

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        return {
            "status": "REVIEW_REQUIRED",
            "topic": topic,
            "url": url,
            "title":
                self.ethics.redact_private_information(
                    title
                ),
            "source_evaluation": source,
            "observations_found":
                len(candidates),
            "candidates": candidates,
            "requests_used":
                self.request_count,
            "stored_automatically": False
        }

    # MODULE 13: KNOWLEDGE STORAGE APPROVAL

    def observation_payload(
        self, candidate
    ):

        return {
            "topic": candidate["topic"],
            "information":
                candidate["information"],
            "source": candidate["source"],
            "confidence":
                candidate["confidence"]
        }

    def request_storage(self, candidate):

        payload = self.observation_payload(
            candidate
        )

        return self.ethics.request_approval(
            "store_observation",
            payload
        )

    def store_observation(
        self,
        candidate,
        approval_id
    ):

        payload = self.observation_payload(
            candidate
        )

        if not self.ethics.validate_research_url(
            payload["source"]
        ):

            return {"status": "BLOCKED"}

        confidence = payload["confidence"]

        if (
            not isinstance(
                confidence, (int, float)
            )
            or not 0 <= confidence <= 0.5
        ):

            return {"status": "BLOCKED"}

        if self.detect_suspicious_instructions(
            payload["information"]
        ):

            return {"status": "BLOCKED"}

        if self.is_duplicate(
            payload["information"]
        ):

            return {"status": "DUPLICATE"}

        permission = self.ethics.authorize(
            "store_observation",
            payload,
            approval_id
        )

        if not permission["allowed"]:
            return permission

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        entry = self.memory.remember(
            topic=payload["topic"],
            information=payload["information"],
            source=payload["source"],
            confidence=payload["confidence"]
        )

        self.learning.record_event(
            "research_observation",
            {
                "entry_id": entry["id"],
                "topic": entry["topic"],
                "verified": False
            }
        )

        return {
            "status": "STORED",
            "entry_id": entry["id"]
        }

    # MODULE 14: PROTECTED RESEARCH ANALYSIS

    def analyze_research(self, topic):

        permission = self.ethics.authorize(
            "analyze_knowledge",
            {"topic": topic}
        )

        if not permission["allowed"]:
            return permission

        reasoning = self.reasoning.think(
            topic
        )

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        return {
            "status": "ANALYZED",
            "reasoning": reasoning,
            "research_priorities":
                self.learning.prioritize_research(),
            "knowledge_gaps":
                self.learning.identify_knowledge_gaps()
        }
