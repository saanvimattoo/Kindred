const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export interface TranscriptionResponse {
  text: string;
}

export interface ConversationResponse {
  conversation_id: string;
  reply: string;
  intent: string;
  stage: string;
  revision: number;
}

async function checkResponse(response: Response) {
  if (!response.ok) {
    const error = await response.json().catch(() => null);

    throw new Error(
      typeof error?.detail === "string"
        ? error.detail
        : "Something went wrong. Please try again."
    );
  }
}

export async function transcribeAudio(
  audioBlob: Blob
): Promise<TranscriptionResponse> {
  const formData = new FormData();

  formData.append("audio", audioBlob, "recording.wav");

  const response = await fetch(
    `${API_BASE_URL}/voice/transcribe`,
    {
      method: "POST",
      body: formData,
    }
  );

  await checkResponse(response);

  return response.json();
}

export async function sendConversationMessage(
  customerId: number,
  message: string,
  conversationId: string | null
): Promise<ConversationResponse> {
  const response = await fetch(
    `${API_BASE_URL}/conversations/stateful-chat`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        customer_id: customerId,
        conversation_id: conversationId,
        message,
      }),
    }
  );

  await checkResponse(response);

  return response.json();
}

export async function synthesizeSpeech(
  text: string
): Promise<Blob> {
  const response = await fetch(
    `${API_BASE_URL}/voice/synthesize`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ text }),
    }
  );

  await checkResponse(response);

  return response.blob();
}