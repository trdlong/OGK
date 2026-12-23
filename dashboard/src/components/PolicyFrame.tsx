// Khung chung cho các trang chỉnh chính sách (Thời gian, Ứng dụng, Website): chọn trẻ, trạng thái tải/lỗi,
// thanh Lưu với thông báo "sẽ áp dụng trong vòng 1 phút" và trạng thái thiết bị xác nhận.
import { ReactNode } from "react";
import { PolicySettings } from "../api";
import { navigate } from "../router";
import { useCurrentChild } from "../state";
import { usePolicy } from "../usePolicy";
import { Button, Card, EmptyState, ErrorState, LoadingState } from "./ui";

export function PolicyFrame({ title, subtitle, children }: { title: string; subtitle: string; children: (p: ReturnType<typeof usePolicy> & { draft: PolicySettings }) => ReactNode }) {
  const child = useCurrentChild();
  const p = usePolicy();
  const head = (
    <div className="page-head">
      <div>
        <h1>{title}</h1>
        <p>
          {subtitle}
          {child ? ` — đang chỉnh cho ${child.display_name}.` : ""}
        </p>
      </div>
    </div>
  );
  if (!child) {
    return (
      <>
        {head}
        <Card>
          <EmptyState title="Chưa có hồ sơ trẻ" text="Thêm hồ sơ trẻ trước khi đặt luật." action={<Button onClick={() => navigate("/children")}>Thêm trẻ</Button>} />
        </Card>
      </>
    );
  }
  return (
    <>
      {head}
      {p.error ? (
        <ErrorState text={p.error} onRetry={p.reload} />
      ) : !p.draft ? (
        <Card>
          <LoadingState />
        </Card>
      ) : (
        <div className="stack">
          {children(p as any)}
          <SaveBar p={p} />
        </div>
      )}
    </>
  );
}

function SaveBar({ p }: { p: ReturnType<typeof usePolicy> }) {
  const devices = p.data?.devices ?? [];
  const synced = devices.every((d) => d.policy_version_ack >= (p.data?.version ?? 0));
  const syncText = !devices.length
    ? "Chưa có máy nào ghép đôi."
    : synced
      ? "Máy của con đã cập nhật."
      : "Máy của con chưa nhận bản này (đang tắt hoặc mất mạng), sẽ nhận khi kết nối lại.";
  return (
    <div className="card row-between savebar">
      <span className="small" aria-live="polite">
        {p.dirty ? (
          <strong>Có thay đổi chưa lưu.</strong>
        ) : p.ackPending ? (
          "Đã lưu — đang chờ máy của con xác nhận (trong vòng 1 phút)…"
        ) : (
          <span className="muted">Chính sách phiên bản {p.data?.version}. {syncText}</span>
        )}
      </span>
      <div className="row">
        <Button variant="ghost" disabled={!p.dirty || p.saving} onClick={p.reset}>Hoàn tác</Button>
        <Button disabled={!p.dirty} loading={p.saving} onClick={() => p.save()}>Lưu thay đổi</Button>
      </div>
    </div>
  );
}
