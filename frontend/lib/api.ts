import type {
  DailyGuidanceRequest,
  GuidanceResponse,
  MuhurthamRequest,
} from "@/types/astrology";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
  "http://localhost:8000";

async function postJson<TRequest, TResponse>(
  path: string,
  payload: TRequest
): Promise<TResponse> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new Error(
      `Cannot reach the calculation server at ${API_BASE_URL}. Make sure the FastAPI backend is running.`
    );
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (typeof errBody.detail === "string" && errBody.detail.trim()) {
        detail = errBody.detail;
      }
    } catch {
      // Ignore JSON parse errors on error bodies
    }
    throw new Error(detail);
  }

  return (await response.json()) as TResponse;
}

export function fetchMuhurtham(
  req: MuhurthamRequest
): Promise<GuidanceResponse> {
  return postJson<MuhurthamRequest, GuidanceResponse>("/api/v1/muhurtham", req);
}

export function fetchDailyGuidance(
  req: DailyGuidanceRequest
): Promise<GuidanceResponse> {
  return postJson<DailyGuidanceRequest, GuidanceResponse>(
    "/api/v1/daily-guidance",
    req
  );
}
