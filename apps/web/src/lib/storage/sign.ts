import {
  AbortMultipartUploadCommand,
  CompleteMultipartUploadCommand,
  CreateMultipartUploadCommand,
  DeleteObjectCommand,
  GetObjectCommand,
  HeadObjectCommand,
  ListPartsCommand,
  PutObjectCommand,
  S3Client,
  type ServiceInputTypes,
  type ServiceOutputTypes,
  UploadPartCommand,
} from "@aws-sdk/client-s3";
import { Upload } from "@aws-sdk/lib-storage";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";
import { PART_BYTES } from "./parts";

export const LINK_SECONDS = 15 * 60;

/** A file that the database has already allowed this user to upload. */
export type PendingFile = { key: string; bytes: number };

/** The parts of an upload request that the browser chooses. */
export type UploadRequest = {
  method?: unknown;
  uploadId?: unknown;
  partNumber?: unknown;
  partNumberMarker?: unknown;
};

function storage() {
  const { R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET } =
    process.env;
  if (
    !R2_ACCOUNT_ID ||
    !R2_ACCESS_KEY_ID ||
    !R2_SECRET_ACCESS_KEY ||
    !R2_BUCKET
  ) {
    throw new Error("Set the R2_ values (see .env.example)");
  }
  const client = new S3Client({
    region: "auto",
    endpoint: `https://${R2_ACCOUNT_ID}.r2.cloudflarestorage.com`,
    credentials: {
      accessKeyId: R2_ACCESS_KEY_ID,
      secretAccessKey: R2_SECRET_ACCESS_KEY,
    },
    requestChecksumCalculation: "WHEN_REQUIRED",
  });
  return { client, Bucket: R2_BUCKET };
}

/**
 * A short-lived link for one step of uploading this file, or null if the step
 * isn't part of an upload. Sizes are signed too, so a link can't store more
 * than the file's allowance.
 */
export async function signUpload(
  { key: Key, bytes }: PendingFile,
  { method, uploadId, partNumber, partNumberMarker }: UploadRequest,
): Promise<string | null> {
  const { client, Bucket } = storage();
  const sign = <I extends ServiceInputTypes, O extends ServiceOutputTypes>(
    command: Parameters<typeof getSignedUrl<ServiceInputTypes, I, O>>[1],
  ) => getSignedUrl(client, command, { expiresIn: LINK_SECONDS });

  if (uploadId === undefined) {
    if (method === "POST")
      return sign(new CreateMultipartUploadCommand({ Bucket, Key }));
    if (method === "PUT" && partNumber === undefined && bytes <= PART_BYTES) {
      return sign(new PutObjectCommand({ Bucket, Key, ContentLength: bytes }));
    }
    return null;
  }
  if (typeof uploadId !== "string" || !uploadId) return null;
  const upload = { Bucket, Key, UploadId: uploadId };
  if (method === "POST")
    return sign(new CompleteMultipartUploadCommand(upload));
  if (method === "DELETE") return sign(new AbortMultipartUploadCommand(upload));
  if (method === "GET") {
    const PartNumberMarker =
      partNumberMarker === undefined ? undefined : String(partNumberMarker);
    return sign(new ListPartsCommand({ ...upload, PartNumberMarker }));
  }
  const parts = Math.ceil(bytes / PART_BYTES);
  if (method !== "PUT" || !Number.isInteger(partNumber)) return null;
  const PartNumber = partNumber as number;
  if (PartNumber < 1 || PartNumber > parts) return null;
  const ContentLength =
    PartNumber < parts ? PART_BYTES : bytes - (parts - 1) * PART_BYTES;
  return sign(new UploadPartCommand({ ...upload, PartNumber, ContentLength }));
}

/** Whether the whole file has arrived in storage. */
export async function hasArrived({
  key: Key,
  bytes,
}: PendingFile): Promise<boolean> {
  const { client, Bucket } = storage();
  try {
    const head = await client.send(new HeadObjectCommand({ Bucket, Key }));
    return head.ContentLength === bytes;
  } catch (error) {
    if (error instanceof Error && error.name === "NotFound") return false;
    throw error;
  }
}

/** A short-lived link to store a whole file in one piece, at exactly its allowed size. */
export async function signWhole({ key: Key, bytes }: PendingFile) {
  const { client, Bucket } = storage();
  const command = new PutObjectCommand({ Bucket, Key, ContentLength: bytes });
  return getSignedUrl(client, command, { expiresIn: LINK_SECONDS });
}

/**
 * A short-lived link to read one file, which the caller may already see. With a name, the
 * browser saves it as a file.
 */
export async function signRead(Key: string, saveAs?: string) {
  const { client, Bucket } = storage();
  const command = new GetObjectCommand({
    Bucket,
    Key,
    ResponseContentDisposition:
      saveAs && `attachment; filename*=UTF-8''${encodeRfc5987(saveAs)}`,
  });
  return getSignedUrl(client, command, { expiresIn: LINK_SECONDS });
}

// encodeURIComponent leaves these, but a header must not have them.
const encodeRfc5987 = (text: string) =>
  encodeURIComponent(text).replace(
    /['()*]/g,
    (c) => "%" + c.charCodeAt(0).toString(16).toUpperCase(),
  );

/** Stores a file of unknown size while it arrives, holding only a few MB of it at a time. */
export async function storeStream(
  Key: string,
  Body: ReadableStream<Uint8Array>,
  ContentType: string,
  signal: AbortSignal,
) {
  const { client, Bucket } = storage();
  const upload = new Upload({
    client,
    params: { Bucket, Key, Body, ContentType },
    partSize: PART_BYTES,
    queueSize: 2,
  });
  const stop = () => void upload.abort();
  signal.addEventListener("abort", stop);
  try {
    await upload.done();
  } finally {
    signal.removeEventListener("abort", stop);
  }
}

/** Deletes a stored file that no longer belongs to anything. */
export async function remove(Key: string) {
  const { client, Bucket } = storage();
  await client.send(new DeleteObjectCommand({ Bucket, Key }));
}
