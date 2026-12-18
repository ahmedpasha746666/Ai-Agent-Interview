import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link, useLocation } from "react-router";
import { z } from "zod";

import { AuthLayout } from "@/components/layout/auth-layout";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/input";
import { useAuthStatus, useLogin } from "@/features/auth/queries";
import { errorMessage } from "@/services/http";
import { useAuthStore } from "@/store/auth-store";

const schema = z.object({
  email: z.email("Enter a valid email address."),
  password: z.string().min(1, "Enter your password."),
  remember: z.boolean(),
});

export default function LoginPage() {
  const login = useLogin();
  const location = useLocation();
  const expired = useAuthStore((state) => state.signOutReason) === "expired";
  const { data: status } = useAuthStatus();
  const { register, handleSubmit, formState } = useForm({
    resolver: zodResolver(schema),
    defaultValues: { email: "", password: "", remember: false },
  });

  return (
    <AuthLayout title="Welcome back" description="Sign in to continue your interview practice.">
      {expired && !login.error && (
        <p role="status" className="mb-5 rounded-lg border border-warning/40 bg-warning/10 px-4 py-3 text-sm">
          Your session ended. Sign in again to continue.
        </p>
      )}
      <form noValidate className="space-y-5" onSubmit={handleSubmit((values) => login.mutate(values))}>
        <Field label="Email" error={formState.errors.email?.message}>
          <Input type="email" autoComplete="email" {...register("email")} />
        </Field>
        <Field label="Password" error={formState.errors.password?.message}>
          <Input type="password" autoComplete="current-password" {...register("password")} />
        </Field>
        <label className="flex cursor-pointer items-center gap-2.5 text-sm">
          <input type="checkbox" className="size-4 accent-primary" {...register("remember")} />
          Keep me signed in on this device
        </label>
        {login.error && (
          <p role="alert" className="text-sm text-destructive">
            {errorMessage(login.error)}
          </p>
        )}
        <Button type="submit" size="lg" className="w-full" loading={login.isPending}>
          Sign in
        </Button>
      </form>
      {status?.registration_open !== false && (
        <p className="mt-6 text-center text-sm text-muted-foreground">
          New here?{" "}
          <Link to="/register" state={location.state} className="font-medium text-foreground underline underline-offset-4">
            Create an account
          </Link>
        </p>
      )}
    </AuthLayout>
  );
}
