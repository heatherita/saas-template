import { useState } from "react";
import { useForm } from 'react-hook-form';
import { RE_ALPHA_NUM, RE_ALPHA_NUM_SPACE, RE_EMAIL } from "@/lib/utils";



type StatusState = "idle" | "loading" | "success" | "error";

function getErrorMessage(err: unknown) {
  if (err instanceof Error) return err.message;
  if (typeof err === "string") return err;
  try {
    return JSON.stringify(err);
  } catch {
    return "Something went wrong.";
  }
}

type FormValues = {
  fullName: string;
  email: string;
  subject: string;
  message: string;
  hp?: string; // honeypot
};

export default function ContactForm() {
  const [status, setStatus] = useState<{ state: StatusState; message: string }>({
    state: "idle",
    message: "",
  });

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
    reset,
    setError,
  } = useForm<FormValues>({
    defaultValues: {
      fullName: "",
      email: "",
      subject: "",
      message: "",
      hp: "",
    },
    mode: "onSubmit", // or "onBlur"
  });


  const onSubmit = async (data: FormValues) => {
    // Honeypot short-circuit
    if ((data.hp || "").trim()) {
      setStatus({ state: "success", message: "Thanks! We’ll reply soon." });
      reset();
      return;
    }

    setStatus({ state: "loading", message: "" });
    try {
      const res = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: data.fullName.trim(),
          email: data.email.trim(),
          subject: data.subject.trim(),
          message: data.message.trim(),
          hp: (data.hp?.trim()?.length ? data.hp.trim() : null),
        }),
      });


      if (!res.ok) {
        // FastAPI 422 shape → map to field errors
        // try {
        const { detail } = await res.json();
        detail?.forEach((e: any) => {
          const field = e?.loc?.[1]; // e.g., "email"
          if (field) setError(field as keyof FormValues, { message: e.msg });
        });
        if (res.status === 429)
          console.log("too many requests. Try again later")

        return;
      }

      setStatus({ state: "success", message: "Thanks! We’ll get back to you within 1–2 business days." });
      reset();
    } catch {
      setError("root", { message: "Failed to send message." });
    }
  };

  const disabled = status.state === "loading" || isSubmitting;



  return (
    <div className="mx-auto max-w-3xl p-4">
      <div className="rounded-xl border p-6 shadow-sm bg-white">
        <h1 className="mb-4 text-2xl font-semibold">Contact Us</h1>

        {/* Global status / server error */}
        {status.state === "error" && (
          <div role="alert" className="mb-3 rounded-md border border-red-300 p-3 text-sm">
            {status.message || "Something went wrong."}
          </div>
        )}
        {status.state === "success" && (
          <div role="status" className="mb-3 rounded-md border border-emerald-300 p-3 text-sm">
            {status.message}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
          {/* Honeypot (hidden from users) */}
          <div className="hidden">
            <label htmlFor="hp">Do not fill this out</label>
            <input id="hp" type="text" autoComplete="off" {...register("hp")} />
          </div>

          <div>
            <label htmlFor="fullName" className="block text-sm mb-1">
              Full name
            </label>
            <input
              id="fullName"
              type="text"
              className="w-full rounded-xl border px-3 h-11"
              placeholder="Jane Doe"
              aria-invalid={!!errors.fullName || undefined}
              {...register("fullName", {
                required: "Full name is required",
                minLength: { value: 2, message: "Must be at least 2 characters" },
                maxLength: { value: 80, message: "Must be under 80 characters" },
                pattern: {
                  value: RE_ALPHA_NUM_SPACE,
                  message: "Only letters, numbers, and spaces",
                },
              })}
            />
            {errors.fullName && (
              <p className="mt-1 text-sm text-red-600">{errors.fullName.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="email" className="block text-sm mb-1">
              Email
            </label>
            <input
              id="email"
              type="email"
              className="w-full rounded-xl border px-3 h-11"
              placeholder="jane@example.com"
              aria-invalid={!!errors.email || undefined}
              {...register("email", {
                required: "Email is required",
                pattern: { value: RE_EMAIL, message: "Enter a valid email" },
              })}
            />
            {errors.email && (
              <p className="mt-1 text-sm text-red-600">{errors.email.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="subject" className="block text-sm mb-1">
              Subject
            </label>
            <input
              id="subject"
              type="text"
              className="w-full rounded-xl border px-3 h-11"
              placeholder="How can we help?"
              aria-invalid={!!errors.subject || undefined}
              {...register("subject", {
                required: "Subject is required",
                minLength: { value: 3, message: "Must be at least 3 characters" },
                maxLength: { value: 100, message: "Must be under 100 characters" },
                pattern: {
                  value: RE_ALPHA_NUM_SPACE,
                  message: "Only letters, numbers, and spaces",
                },
              })}
            />
            {errors.subject && (
              <p className="mt-1 text-sm text-red-600">{errors.subject.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="message" className="block text-sm mb-1">
              Message
            </label>
            <textarea
              id="message"
              className="w-full rounded-xl border px-3 py-2 min-h-28"
              placeholder="Write your message…"
              aria-invalid={!!errors.message || undefined}
              {...register("message", {
                required: "Message is required",
                minLength: { value: 10, message: "Please add more detail (10+ chars)" },
                maxLength: { value: 2000, message: "Too long (max 2000 chars)" },
              })}
            />
            {errors.message && (
              <p className="mt-1 text-sm text-red-600">{errors.message.message}</p>
            )}
          </div>

          <div className="flex items-center gap-3">
            <button
              type="submit"
              disabled={disabled}
              className="h-11 rounded-xl bg-emerald-600 px-5 text-white disabled:opacity-60"
            >
              {disabled ? "Sending…" : "Send"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
