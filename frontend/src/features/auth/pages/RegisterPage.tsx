import React, { useState } from "react";
import { useForm } from 'react-hook-form';
import NavItem from "@/shared/ui/NavItem";
import { MessageSquareText, Eye, EyeOff, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { AuthShell } from "@/features/auth/components/AuthShell"
import { useAuth } from "@/app/providers/auth-provider"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { extractErrorMessage, RE_ALPHA_NUM, RE_ALPHA_NUM_SPACE, RE_ALPHA_NUM_HYPHEN, RE_EMAIL } from "@/lib/utils";
import { useNavigate } from "react-router-dom";
import { BRAND_NAME } from "@/shared/lib/env";

type FormValues = {
  email: string;
  password: string;
  confirm: string;
  username: string;
  fullname: string;
  domain_name: string;
  url?: string;
};

export function RegisterPage() {
  const { registerUser } = useAuth();
  const navigate = useNavigate();

  const [showPw, setShowPw] = React.useState(false);
  const [ack, setAck] = useState(false); // NEW
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>();


  const pwd = watch("password");

  const onSubmit = async (data: FormValues) => {
    setError(null);
    try {
      const url = data.url?.trim();
      await registerUser({ ...data, url: url || null });
      navigate("/gallery", { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err) || "Registration failed");
    }
  };


  return (
    <AuthShell title={`Create your ${BRAND_NAME} account`}>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-3">

        {/* Email */}
        <div>
          <label className="block text-sm font-medium mb-1" htmlFor="email">
            Email
          </label>
          <input
            id="email"
            className="w-full rounded-md border p-2"
            type="email"
            {...register("email", {
              required: "Email is required",
              pattern: {
                value: RE_EMAIL,
                message: "Enter a valid email address",
              },
            })}
          />
          {errors.email && <p className="text-xs text-red-600">{errors.email.message}</p>}


          {/* Password + Eye toggle */}
          <div className="relative">
            <label className="block text-sm font-medium mb-1" htmlFor="password">
              Password
            </label>
            <input
              id="password"
              className="w-full rounded-md border p-2 pr-10"
              type={showPw ? "text" : "password"}
              {...register("password", {
                required: "Required",
                minLength: { value: 8, message: "At least 8 chars" },
                pattern: { value: RE_ALPHA_NUM, message: "Letters/numbers only" },
              })}
            />
            <button
              type="button"
              tabIndex={-1}
              onClick={() => setShowPw((prev) => !prev)}
              className="absolute right-3 top-8 text-gray-500 hover:text-gray-700"
            >
              {showPw ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
            {errors.password && (
              <p className="text-xs text-red-600">{errors.password.message}</p>
            )}
          </div>
          {/* Confirm Password + Eye toggle */}
          <div className="relative">
            <label className="block text-sm font-medium mb-1" htmlFor="confirm">
              Confirm Password
            </label>
            <input
              id="confirm"
              className="w-full rounded-md border p-2 pr-10"
              type={showPw ? "text" : "password"}
              {...register("confirm", {
                required: "Required",
                validate: v => v === pwd || "Passwords do not match",
              })}
            />
            <button
              type="button"
              tabIndex={-1}
              onClick={() => setShowPw((prev) => !prev)}
              className="absolute right-3 top-8 text-gray-500 hover:text-gray-700"
            >
              {showPw ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
            {errors.confirm && (
              <p className="text-xs text-red-600 mt-1">{errors.confirm.message}</p>
            )}
          </div>
        </div>
        {/* Username */}
        <div>
          <label className="block text-sm font-medium mb-1" htmlFor="username">
            Username
          </label>
          <input
            id="username"
            className="w-full rounded-md border p-2"
            {...register("username", {
              required: "Required",
              pattern: { value: RE_ALPHA_NUM, message: "No spaces or symbols" },
            })}
          />
          {errors.username && (
            <p className="text-xs text-red-600">{errors.username.message}</p>
          )}
        </div>
        {/* Full name */}

        <div>
          <label className="block text-sm font-medium mb-1" htmlFor="fullname">
            Full Name
          </label>
          <input
            id="fullname"
            className="w-full rounded-md border p-2"
            {...register("fullname", {
              required: "Required",
              pattern: { value: RE_ALPHA_NUM_SPACE, message: "Letters/numbers only" },
              validate: (v) => v.trim() !== "" || "Cannot be spaces only",
            })}
          />
          {errors.fullname && (
            <p className="text-xs text-red-600">{errors.fullname.message}</p>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium mb-1" htmlFor="domain_nam">
            Organization
          </label>
          <input
            id="domain_name"
            className="w-full rounded-md border p-2"
            {...register("domain_name", {
              required: "Required",
              pattern: { value: RE_ALPHA_NUM_HYPHEN, message: "Letters/numbers only, no spaces" },
              validate: (v) => v.trim() !== "" || "Cannot be spaces only",
            })}
          />
          {errors.domain_name && (
            <p className="text-xs text-red-600">{errors.domain_name.message}</p>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium mb-1" htmlFor="url">
            Website
          </label>
          <input
            id="url"
            className="w-full rounded-md border p-2"
            type="url"
            placeholder="https://example.com"
            {...register("url", {
              validate: (v) => {
                if (!v?.trim()) return true;
                try {
                  const parsed = new URL(v);
                  return ["http:", "https:"].includes(parsed.protocol) || "Enter a valid URL";
                } catch {
                  return "Enter a valid URL";
                }
              },
            })}
          />
          {errors.url && (
            <p className="text-xs text-red-600">{errors.url.message}</p>
          )}
        </div>

        {/* Demo acknowledgment (blocks submit) */}
        <Dialog>
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
            <label htmlFor="demoAck" className="flex items-start gap-2">
              <input
                id="demoAck"
                type="checkbox"
                className="mt-1"
                checked={ack}
                onChange={(e) => setAck(e.target.checked)}
                required
              />
              <span className="text-sm text-slate-800">
               I agree not to upload violent, pornographic, political, hateful, illegal, or otherwise inappropriate content, and I understand that content I upload may be viewed and reused by others.{" "}
                <DialogTrigger asChild>
                  <button type="button" className="underline underline-offset-2">
                    Details
                  </button>
                </DialogTrigger>
              </span>
            </label>
          </div>

          {/* Optional modal details */}
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Demo environment</DialogTitle>
              <DialogDescription>
                • This portal is a shared application environment for tenant-based accounts.<br />
                • Upload only content that you created or have permission to share.<br />
                • Do not upload violent, pornographic, hateful, illegal, or political content.<br />
                • Other users may view, download, reuse, modify, remix, or build upon content you upload.<br />
                • Content may be removed at any time at the discretion of the site administrators.<br />
                • Do not upload anything that you would consider private, confidential, or commercially valuable.<br />
                • By uploading content, you acknowledge that others may use it in ways you did not anticipate.
              </DialogDescription>
            </DialogHeader>
          </DialogContent>
        </Dialog>
        {error && <p className="text-sm text-red-600">{error}</p>}
        {message && <p className="text-sm text-red-600">{message}</p>}
        <div className="flex items-center justify-between">
          <span className="text-xs text-slate-500">By continuing you accept our terms.</span>
          <Button type="submit" disabled={!ack} title={!ack ? "Please acknowledge the demo notice" : undefined}>
            {"Create account"}</Button>
        </div>
      </form>
      <Separator className="my-4" />
      <p className="text-sm text-slate-600">Already have an account?
        <NavItem to="/signin" icon={MessageSquareText} label="Sign in" />
      </p>
    </AuthShell>
  );
}
