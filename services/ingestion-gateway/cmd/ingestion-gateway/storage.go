package main

import (
	"bytes"
	"context"
	"net/url"

	"github.com/minio/minio-go/v7"
	"github.com/minio/minio-go/v7/pkg/credentials"
)

type rawStore struct {
	client *minio.Client
	bucket string
}

func (s *rawStore) saveEInvoice(ctx context.Context, hash string, raw []byte) (string, error) {
	key := "einvoices/" + hash + ".json"
	_, err := s.client.PutObject(ctx, s.bucket, key,
		bytes.NewReader(raw), int64(len(raw)),
		minio.PutObjectOptions{ContentType: "application/json"})
	return key, err
}

func newRawStore(cfg config) (*rawStore, error) {
	endpoint, err := url.Parse(cfg.S3Endpoint)
	if err != nil {
		return nil, err
	}
	client, err := minio.New(endpoint.Host, &minio.Options{
		Creds:  credentials.NewStaticV4(cfg.S3AccessKey, cfg.S3SecretKey, ""),
		Secure: endpoint.Scheme == "https",
	})
	if err != nil {
		return nil, err
	}
	return &rawStore{client: client, bucket: cfg.S3Bucket}, nil
}

func (s *rawStore) savePDF(ctx context.Context, hash string, raw []byte) (string, error) {
	key := "emails/" + hash + ".pdf"
	_, err := s.client.PutObject(ctx, s.bucket, key,
		bytes.NewReader(raw), int64(len(raw)),
		minio.PutObjectOptions{ContentType: "application/pdf"})
	return key, err
}
