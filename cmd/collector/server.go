package main

import (
	"encoding/binary"
	"fmt"
	"log"
	"net"
	"os"
	"os/signal"
	"syscall"
	"time"
)

// UDPFlowCollector listens for UDP packets and processes flow records
type UDPFlowCollector struct {
	port     int
	addr     string
	conn     *net.UDPConn
	stopChan chan struct{}
	doneChan chan struct{}
	logLevel string
}

// NewUDPFlowCollector creates a new UDP flow collector
func NewUDPFlowCollector(port int, logLevel string) *UDPFlowCollector {
	return &UDPFlowCollector{
		port:     port,
		addr:     fmt.Sprintf("0.0.0.0:%d", port),
		stopChan: make(chan struct{}),
		doneChan: make(chan struct{}),
		logLevel: logLevel,
	}
}

// ListenAndServe starts the UDP server and blocks until stopped
func (c *UDPFlowCollector) ListenAndServe() error {
	addr, err := net.ResolveUDPAddr("udp", c.addr)
	if err != nil {
		return fmt.Errorf("failed to resolve UDP address: %w", err)
	}

	conn, err := net.ListenUDP("udp", addr)
	if err != nil {
		return fmt.Errorf("failed to listen on UDP: %w", err)
	}
	c.conn = conn
	defer conn.Close()

	log.Printf("[collector] UDP server listening on %s", c.addr)

	// Handle shutdown signals
	sigChan := make(chan os.Signal, 1)
	signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)

	go c.handlePackets()

	select {
	case sig := <-sigChan:
		log.Printf("[collector] Received signal %v, shutting down", sig)
		close(c.stopChan)
		<-c.doneChan
	case <-c.stopChan:
		// Explicit stop
	}

	return nil
}

// handlePackets continuously reads packets from UDP connection
func (c *UDPFlowCollector) handlePackets() {
	defer close(c.doneChan)

	buf := make([]byte, 4096)
	for {
		select {
		case <-c.stopChan:
			log.Println("[collector] handlePackets exiting")
			return
		default:
		}

		c.conn.SetReadDeadline(time.Now().Add(1 * time.Second))
		n, clientAddr, err := c.conn.ReadFromUDP(buf)
		if err != nil {
			if netErr, ok := err.(net.Error); ok && netErr.Timeout() {
				continue
			}
			log.Printf("[collector] Error reading from UDP: %v", err)
			continue
		}

		c.processPacket(buf[:n], clientAddr)
	}
}

// processPacket handles a single UDP packet
func (c *UDPFlowCollector) processPacket(data []byte, clientAddr *net.UDPAddr) {
	record, err := ParseFlowRecord(data)
	if err != nil {
		log.Printf("[collector] Failed to parse packet from %v: %v", clientAddr, err)
		return
	}

	jsonData, err := record.ToJSON()
	if err != nil {
		log.Printf("[collector] Failed to serialize record: %v", err)
		return
	}

	// Output JSON to stdout for downstream processing
	fmt.Println(string(jsonData))
}