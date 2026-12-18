import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link, useLocation } from "react-router";
import { z } from "zod";

import { AuthLayout } from "@/components/layout/auth-layout";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/input";
import { useAuthStatus, useRegister } from "@/features/auth/queries";
import { errorMessage } from "@/services/http";

const schema = z.object({
  name: z.string().trim().min(1, "Enter your name.").max(120, "Use 120 characters or fewer."),
  email: z.email("Enter a valid email address."),
  password: z
    .string()
    .min(8, "Use at least 8 characters.")
    .max(128, "Use 128 characters or fewer.")
    .regex(/[A-Za-z]/, "Include at least one letter.")
    .regex(/\d/, "Include at least one number."),
});

export default function RegisterPage() {
  const signUp = useRegister();
  const location = useLocation();
  const { data: status } = useAuthStatus();
  const { register, handleSubmit, formState } = useForm({
    resolver: zodResolver(schema),
    defaultValues: { name: "", email: "", password: "" },
  });
  const closed = status?.registration_open === false;

  return (
    <AuthLayout
      title="Create your account"
      description="Your account is stored on this server only and keeps your interviews private to you."
    >
      {closed ? (
        <p role="status" className="rounded-lg border border-warning/40 bg-warning/10 px-4 py-3 text-sm">
          Sign-up is turned off on this server. Ask its administrator for an account.
        </p>
      ) : (
        <form noValidate className="space-y-5" onSubmit={handleSubmit((values) => signUp.mutate(values))}>
          <Field label="Name" error={formState.errors.name?.message}>
            <Input autoComplete="name" {...register("name")} />
          </Field>
          <Field label="Email" error={formState.errors.email?.message}>
            <Input type="email" autoComplete="email" {...register("email")} />
          </Field>
          <Field
            label="Password"
            hint="At least 8 characters, with a letter and a number."
            error={formState.errors.password?.message}
          >
            <Input type="password" autoComplete="new-password" {...register("password")} />
          </Field>
          {signUp.error && (
            <p role="alert" className="text-sm text-destructive">
              {errorMessage(signUp.error)}
            </p>
          )}
          <Button type="submit" size="lg" className="w-full" loading={signUp.isPending}>
            Create account
          </Button>
        </form>
      )}
      <p className="mt-6 text-center text-sm text-muted-foreground">
        Already have an account?{" "}
        <Link to="/login" state={location.state} className="font-medium text-foreground underline underline-offset-4">
          Sign in
        </Link>
      </p>
    </AuthLayout>
  );
}
